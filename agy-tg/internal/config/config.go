package config

import (
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strconv"
	"strings"
	"time"
)

const (
	DefaultOwnerID         = "931592129"
	DefaultBotUsername     = "agentsensebot"
	DefaultFallbackBaseURL = "http://100.115.156.202:20128/v1"
	DefaultFallbackModel   = "advisor-or-reviewer"
	DefaultMaxAttachBytes  = 50 * 1024 * 1024 // 50 MiB (Telegram Bot API limit)
	DefaultMaxInboundBytes = 20 * 1024 * 1024 // 20 MiB (Telegram Bot API getFile limit)
)

// Config holds all runtime settings loaded from environment variables.
// Secrets are never hardcoded; they are read strictly from env at runtime.
type Config struct {
	HomeDir         string
	HermesDir       string
	RuntimeDir      string
	SocketPath      string
	DBPath          string
	CacheDir        string
	AgyBinary       string
	TelegramToken   string
	TelegramAPIBase string
	BotUsername     string
	OwnerID         string
	AllowedChats    map[string]struct{}

	TurnTimeout          time.Duration
	SessionIdleTTL       time.Duration
	ProgressEditInterval time.Duration
	ProgressCharLimit    int
	TypingInterval       time.Duration
	PollTimeout          time.Duration
	MaxAttachBytes       int64
	MaxInboundBytes      int64

	FallbackMode     string // "ninerouter" or "pause"
	FallbackBaseURL  string
	FallbackModel    string
	FallbackAPIKey   string
	DefaultStickyOn  bool
	DirectSlash      bool
	DefaultReasoning bool
	ProjectsDir      string

	CronEnabled    bool
	CronJobsPath   string
	CronScriptsDir string
}

// Load constructs Config from environment variables with cross-platform defaults
// (preserving VM 111 paths when HOME/USERPROFILE point there).
func Load() Config {
	loadDotEnvDefaults()
	home := resolveHomeDir()
	hermesDir := envOr("HERMES_HOME", filepath.Join(home, ".hermes"))
	defaultRuntimeDir := filepath.Join(hermesDir, "agy-tg", "runtime")
	legacyRuntimeDir := filepath.Join(hermesDir, "agy-telegram-router", "runtime")
	if _, err := os.Stat(filepath.Join(defaultRuntimeDir, "state.json")); err != nil {
		if _, lerr := os.Stat(filepath.Join(legacyRuntimeDir, "state.json")); lerr == nil {
			defaultRuntimeDir = legacyRuntimeDir
		}
	}
	runtimeDir := expandTilde(envOr("AGY_TG_RUNTIME_DIR", defaultRuntimeDir), home)
	socketPath := expandTilde(envOr("AGY_TG_SOCKET_PATH", filepath.Join(runtimeDir, "router.sock")), home)
	dbPath := expandTilde(firstNonEmpty(
		os.Getenv("AGY_TG_STATE_PATH"),
		os.Getenv("AGY_TG_DB_PATH"),
		filepath.Join(runtimeDir, "state.json"),
	), home)
	cacheDir := expandTilde(envOr("AGY_TG_CACHE_DIR", filepath.Join(hermesDir, "cache")), home)
	projectsDir := expandTilde(strings.TrimSpace(os.Getenv("AGY_TG_PROJECTS_DIR")), home)

	allowed := parseSet(envOr("AGY_TG_ALLOWED_CHATS", "-1004325835124,-1004421355449,-5327996327,931592129"))
	ownerID := envOr("AGY_TG_OWNER_ID", DefaultOwnerID)
	allowed[ownerID] = struct{}{}

	fallbackKey := firstNonEmpty(
		os.Getenv("AGY_TG_FALLBACK_API_KEY"),
		os.Getenv("HERMES_CUSTOM_100_115_156_202_20128_API_KEY"),
		os.Getenv("OPENAI_API_KEY"),
	)
	fallbackMode := strings.ToLower(strings.TrimSpace(envOr("AGY_TG_FALLBACK_MODE", "ninerouter")))
	if fallbackMode != "pause" && fallbackMode != "ninerouter" {
		fallbackMode = "ninerouter"
	}

	cronEnabled := strings.ToLower(strings.TrimSpace(envOr("AGY_TG_CRON_ENABLED", "true"))) != "false"
	defaultStickyOn := strings.ToLower(strings.TrimSpace(envOr("AGY_TG_DEFAULT_ON", "false"))) == "true"
	directSlash := fallbackMode == "pause"
	if rawDS := strings.ToLower(strings.TrimSpace(os.Getenv("AGY_TG_DIRECT_SLASH"))); rawDS != "" {
		directSlash = rawDS == "true" || rawDS == "1"
	}
	defaultReasoning := strings.ToLower(strings.TrimSpace(envOr("AGY_TG_REASONING", "true"))) != "false"

	idleTTL := 30 * time.Minute
	if rawMin := strings.TrimSpace(os.Getenv("AGY_TG_IDLE_TTL_MIN")); rawMin != "" {
		if m, err := strconv.Atoi(rawMin); err == nil && m >= 0 {
			idleTTL = time.Duration(m) * time.Minute
		}
	}

	return Config{
		HomeDir:              home,
		HermesDir:            hermesDir,
		RuntimeDir:           runtimeDir,
		SocketPath:           socketPath,
		DBPath:               dbPath,
		CacheDir:             cacheDir,
		AgyBinary:            expandTilde(resolveAgyBinary(), home),
		TelegramToken:        strings.TrimSpace(os.Getenv("TELEGRAM_BOT_TOKEN")),
		TelegramAPIBase:      strings.TrimRight(envOr("TELEGRAM_API_BASE", "https://api.telegram.org"), "/"),
		BotUsername:          strings.TrimPrefix(envOr("AGY_TG_BOT_USERNAME", DefaultBotUsername), "@"),
		OwnerID:              ownerID,
		AllowedChats:         allowed,
		TurnTimeout:          30 * time.Minute,
		SessionIdleTTL:       idleTTL,
		ProgressEditInterval: 500 * time.Millisecond,
		ProgressCharLimit:    3500,
		TypingInterval:       4500 * time.Millisecond,
		PollTimeout:          30 * time.Second,
		MaxAttachBytes:       DefaultMaxAttachBytes,
		MaxInboundBytes:      DefaultMaxInboundBytes,
		FallbackMode:         fallbackMode,
		FallbackBaseURL:      strings.TrimRight(envOr("AGY_TG_FALLBACK_BASE_URL", DefaultFallbackBaseURL), "/"),
		FallbackModel:        envOr("AGY_TG_FALLBACK_MODEL", DefaultFallbackModel),
		FallbackAPIKey:       fallbackKey,
		DefaultStickyOn:      defaultStickyOn,
		DirectSlash:          directSlash,
		DefaultReasoning:     defaultReasoning,
		ProjectsDir:          projectsDir,
		CronEnabled:          cronEnabled,
		CronJobsPath:         envOr("AGY_TG_CRON_JOBS_PATH", filepath.Join(hermesDir, "cron", "jobs.json")),
		CronScriptsDir:       envOr("AGY_TG_CRON_SCRIPTS_DIR", filepath.Join(hermesDir, "scripts")),
	}
}

func envOr(key, def string) string {
	if v := strings.TrimSpace(os.Getenv(key)); v != "" {
		return v
	}
	return def
}

func resolveHomeDir() string {
	if h := resolveHomeDirRaw(); h != "" {
		return h
	}
	return "/home/agentops"
}

func expandTilde(p, home string) string {
	if home == "" {
		return p
	}
	if p == "~" {
		return home
	}
	if strings.HasPrefix(p, "~/") || strings.HasPrefix(p, `~\`) {
		return filepath.Join(home, p[2:])
	}
	return p
}

func resolveAgyBinary() string {
	if v := strings.TrimSpace(os.Getenv("AGY_ROUTER_BINARY")); v != "" {
		return v
	}
	if runtime.GOOS == "windows" {
		for _, cand := range []string{"agy.exe", "agy.cmd", "agy"} {
			if p, err := exec.LookPath(cand); err == nil && strings.TrimSpace(p) != "" {
				return p
			}
		}
		home := resolveHomeDirRaw()
		localApp := strings.TrimSpace(os.Getenv("LOCALAPPDATA"))
		appData := strings.TrimSpace(os.Getenv("APPDATA"))
		var winCands []string
		if home != "" {
			winCands = append(winCands,
				filepath.Join(home, ".local", "bin", "agy.exe"),
				filepath.Join(home, ".antigravity", "bin", "agy.exe"),
			)
		}
		if localApp != "" {
			winCands = append(winCands,
				filepath.Join(localApp, "Programs", "Antigravity", "bin", "agy.exe"),
				filepath.Join(localApp, "Programs", "Antigravity", "bin", "agy.cmd"),
				filepath.Join(localApp, "Programs", "agy", "agy.exe"),
			)
		}
		if appData != "" {
			winCands = append(winCands, filepath.Join(appData, "npm", "agy.cmd"))
		}
		for _, p := range winCands {
			if info, err := os.Stat(p); err == nil && !info.IsDir() {
				return p
			}
		}
		return "agy.exe"
	}
	if _, err := os.Stat("/usr/local/bin/agy"); err == nil {
		return "/usr/local/bin/agy"
	}
	if p, err := exec.LookPath("agy"); err == nil && strings.TrimSpace(p) != "" {
		return p
	}
	return "/usr/local/bin/agy"
}

func firstNonEmpty(vals ...string) string {
	for _, v := range vals {
		if t := strings.TrimSpace(v); t != "" {
			return t
		}
	}
	return ""
}

func parseSet(csv string) map[string]struct{} {
	out := make(map[string]struct{})
	for _, part := range strings.Split(csv, ",") {
		if t := strings.TrimSpace(part); t != "" {
			out[t] = struct{}{}
		}
	}
	return out
}
