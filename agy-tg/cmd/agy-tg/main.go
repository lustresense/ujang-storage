package main

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"os"
	"os/exec"
	"os/signal"
	"strings"
	"syscall"
	"time"

	"agy-tg/internal/config"
	"agy-tg/internal/cron"
	"agy-tg/internal/fallback"
	"agy-tg/internal/hook"
	"agy-tg/internal/router"
	"agy-tg/internal/socket"
	"agy-tg/internal/state"
	"agy-tg/internal/telegram"
)

const version = "0.0.16"

func main() {
	if code := runCLI(os.Args[1:], os.Stdout, os.Stderr); code != 0 {
		os.Exit(code)
	}
}

func runCLI(args []string, stdout, stderr io.Writer) int {
	sub := "serve"
	if len(args) > 0 {
		sub = args[0]
	}

	switch sub {
	case "version", "--version", "-v":
		_, _ = fmt.Fprintf(stdout, "agy-tg %s\n", version)
		return 0
	case "hook-session-start":
		return runHookSessionStart(stdout, stderr)
	case "check":
		return runCheck(stdout, stderr)
	case "cron":
		return runCron(args[1:], stdout, stderr)
	case "serve":
		runServe()
		return 0
	case "serve-socket":
		runServeSocket()
		return 0
	default:
		_, _ = fmt.Fprintf(stderr, "Usage: agy-tg [serve|serve-socket|hook-session-start|check|cron|version]\n")
		return 2
	}
}

func runCron(args []string, stdout, stderr io.Writer) int {
	if len(args) < 1 || args[0] != "create" {
		_, _ = fmt.Fprintf(stderr, "Usage: agy-tg cron create <schedule> --name <name> --script <script> [--no-agent] [--deliver <target>]\n")
		return 2
	}
	cfg := config.Load()
	job, err := cron.RunCreateCLI(cfg.CronJobsPath, args[1:])
	if err != nil {
		_, _ = fmt.Fprintf(stderr, "cron create error: %v\n", err)
		return 1
	}
	out, _ := json.Marshal(job)
	_, _ = fmt.Fprintln(stdout, string(out))
	return 0
}

func runHookSessionStart(stdout, stderr io.Writer) int {
	cfg := config.Load()
	out, err := hook.BuildSessionStartJSON(cfg.HermesDir)
	if err != nil {
		_, _ = fmt.Fprintf(stderr, "hook-session-start error: %v\n", err)
		return 1
	}
	_, _ = stdout.Write(out)
	_, _ = stdout.Write([]byte("\n"))
	return 0
}

func runCheck(stdout, stderr io.Writer) int {
	cfg := config.Load()
	_, _ = fmt.Fprintf(stdout, "agy-tg %s preflight check\n", version)
	_, _ = fmt.Fprintf(stdout, "  StatePath:       %s\n", cfg.DBPath)
	_, _ = fmt.Fprintf(stdout, "  SocketPath:      %s\n", cfg.SocketPath)
	_, _ = fmt.Fprintf(stdout, "  CacheDir:        %s\n", cfg.CacheDir)
	_, _ = fmt.Fprintf(stdout, "  AgyBinary:       %s\n", cfg.AgyBinary)
	_, _ = fmt.Fprintf(stdout, "  FallbackMode:    %s (%s / %s)\n", cfg.FallbackMode, cfg.FallbackBaseURL, cfg.FallbackModel)
	_, _ = fmt.Fprintf(stdout, "  DirectSlash:     %v\n", cfg.DirectSlash)
	_, _ = fmt.Fprintf(stdout, "  Reasoning:       %v\n", cfg.DefaultReasoning)
	_, _ = fmt.Fprintf(stdout, "  CronEnabled:     %v (%s)\n", cfg.CronEnabled, cfg.CronJobsPath)
	_, _ = fmt.Fprintf(stdout, "  TokenConfigured: %v\n", cfg.TelegramToken != "")

	if _, err := os.Stat(cfg.AgyBinary); err != nil {
		if _, lpErr := exec.LookPath(cfg.AgyBinary); lpErr != nil {
			_, _ = fmt.Fprintf(stderr, "FAIL: AGY binary not found: %v\n", err)
			return 1
		}
	}
	if cfg.CronEnabled {
		jobs, err := cron.LoadJobs(cfg.CronJobsPath)
		if err != nil {
			_, _ = fmt.Fprintf(stdout, "  CronJobs:        unavailable (%v)\n", err)
		} else {
			_, _ = fmt.Fprintf(stdout, "  CronJobs:        %d enabled script jobs\n", len(jobs))
		}
	}
	_, _ = fmt.Fprintln(stdout, "OK")
	return 0
}

func runServe() {
	cfg := config.Load()
	if cfg.TelegramToken == "" {
		log.Fatal("TELEGRAM_BOT_TOKEN is required to run agy-tg serve")
	}
	releaseLock, err := acquireServeLock(cfg.RuntimeDir)
	if err != nil {
		log.Fatalf("agy-tg serve lock failed: %v", err)
	}
	defer releaseLock()

	store, err := state.Open(cfg.DBPath)
	if err != nil {
		log.Fatalf("open state db: %v", err)
	}
	defer store.Close()

	if n, err := store.MarkInterrupted(); err == nil && n > 0 {
		log.Printf("marked %d previously running jobs as interrupted", n)
	}

	tgClient := telegram.NewClient(cfg.TelegramToken, cfg.TelegramAPIBase)
	fb := fallback.NewClient(cfg.FallbackMode, cfg.FallbackBaseURL, cfg.FallbackModel, cfg.FallbackAPIKey, cfg.HermesDir)
	disp := router.NewDispatcher(cfg, store, tgClient, fb)

	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	// Terminate all live non-ACP stream-json child process trees cleanly on SIGTERM/SIGINT
	// BEFORE poller finishes draining and BEFORE store.Close() runs.
	shutdownDone := make(chan struct{})
	go func() {
		<-ctx.Done()
		disp.Shutdown()
		close(shutdownDone)
	}()

	disp.StartIdleReaper(ctx, cfg.SessionIdleTTL)
	disp.StartLiveUsage(ctx)
	go func() {
		cmdCtx, cancel := context.WithTimeout(ctx, 10*time.Second)
		defer cancel()
		router.RegisterBotCommands(cmdCtx, tgClient)
	}()

	var runner *cron.Runner
	if cfg.CronEnabled {
		runner = cron.NewRunner(cfg.CronJobsPath, cfg.CronScriptsDir, cfg.HomeDir, tgClient)
		if count, err := runner.Start(ctx); err != nil {
			log.Printf("cron scheduler disabled (load error): %v", err)
			runner = nil
		} else {
			log.Printf("cron scheduler started with %d enabled script jobs", count)
		}
	}

	cronCB := cron.NewCallbackHandler(cfg.OwnerID, cfg.CronScriptsDir, cfg.HomeDir, tgClient)
	cbRouter := func(cbCtx context.Context, cb *telegram.CallbackQuery) {
		if cb != nil && strings.HasPrefix(cb.Data, "agy:") {
			disp.HandleCallback(cbCtx, cb)
			return
		}
		cronCB.Handle(cbCtx, cb)
	}
	poller := telegram.NewPoller(tgClient, store, cfg.PollTimeout, disp.HandleMessage, cbRouter)
	poller.SetOrderedDispatch(disp.StartOrdered, disp.IsFastStop)
	log.Printf("agy-tg %s serving Telegram -> AGY non-ACP stream-json (fallback=%s, state=%s)", version, cfg.FallbackMode, cfg.DBPath)
	err = poller.Run(ctx)
	stop()
	<-shutdownDone
	if runner != nil {
		runner.Wait(5 * time.Second)
	}
	if err != nil && err != context.Canceled {
		log.Fatalf("poller exited with error: %v", err)
	}
	log.Println("agy-tg stopped cleanly")
}

func runServeSocket() {
	cfg := config.Load()

	store, err := state.Open(cfg.DBPath)
	if err != nil {
		log.Fatalf("open state db: %v", err)
	}
	defer store.Close()

	if n, err := store.MarkInterrupted(); err == nil && n > 0 {
		log.Printf("marked %d previously running jobs as interrupted", n)
	}

	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	srv := socket.NewServer(cfg, store)
	if err := srv.Serve(ctx); err != nil && err != context.Canceled {
		log.Fatalf("serve-socket exited with error: %v", err)
	}
	log.Println("agy-tg serve-socket stopped cleanly")
}
