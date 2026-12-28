package cron

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"time"

	"agy-tg/internal/redact"
	"agy-tg/internal/telegram"

	robcron "github.com/robfig/cron/v3"
)

const maxCronOutputBytes = 512 * 1024

type cappedBuffer struct {
	buf       bytes.Buffer
	limit     int
	truncated bool
}

func (c *cappedBuffer) Write(p []byte) (int, error) {
	n := len(p)
	if c.limit <= 0 {
		return n, nil
	}
	rem := c.limit - c.buf.Len()
	if rem > 0 {
		if len(p) > rem {
			_, _ = c.buf.Write(p[:rem])
			c.truncated = true
		} else {
			_, _ = c.buf.Write(p)
		}
	} else if len(p) > 0 {
		c.truncated = true
	}
	return n, nil
}

func (c *cappedBuffer) String() string {
	if !c.truncated {
		return c.buf.String()
	}
	return c.buf.String() + "\n...[truncated]"
}

// Job mirrors the relevant fields of ~/.hermes/cron/jobs.json for script jobs.
type Job struct {
	ID       string `json:"id"`
	Name     string `json:"name"`
	Script   string `json:"script"`
	Enabled  bool   `json:"enabled"`
	Workdir  string `json:"workdir"`
	Deliver  string `json:"deliver"` // "telegram" / "origin" delivers stdout; "local" only logs locally
	State    string `json:"state"`
	Schedule struct {
		Kind    string `json:"kind"` // "cron", "interval", or "once"
		Expr    string `json:"expr"`
		Minutes int    `json:"minutes"`
		RunAt   string `json:"run_at"`
	} `json:"schedule"`
	Repeat *struct {
		Times     *int `json:"times"`
		Completed int  `json:"completed"`
	} `json:"repeat"`
	Origin *struct {
		Platform string `json:"platform"`
		ChatID   string `json:"chat_id"`
		ThreadID string `json:"thread_id"`
	} `json:"origin"`
}

// Runner loads enabled script jobs from jobs.json, watches for dynamic updates,
// supports recurring (cron/interval) and one-shot (`once`) jobs, and runs them safely.
type Runner struct {
	jobsPath       string
	scriptsDir     string
	homeDir        string
	sender         telegram.Sender
	sched          *robcron.Cron
	loc            *time.Location
	reloadInterval time.Duration

	mu            sync.Mutex
	activeJobs    map[string]bool
	cronEntries   map[string]robcron.EntryID
	onceTimers    map[string]*time.Timer
	jobSignatures map[string]string
	lastMod       time.Time
	lastSize      int64
	done          chan struct{}
}

// NewRunner builds a lightweight cron scheduler compatible with Hermes jobs.json.
func NewRunner(jobsPath, scriptsDir, homeDir string, sender telegram.Sender) *Runner {
	loc := jakartaLoc()
	return &Runner{
		jobsPath:       jobsPath,
		scriptsDir:     scriptsDir,
		homeDir:        homeDir,
		sender:         sender,
		sched:          robcron.New(robcron.WithLocation(loc)),
		loc:            loc,
		reloadInterval: 15 * time.Second,
		activeJobs:     make(map[string]bool),
		cronEntries:    make(map[string]robcron.EntryID),
		onceTimers:     make(map[string]*time.Timer),
		jobSignatures:  make(map[string]string),
	}
}

// SetReloadInterval overrides the jobs.json watch interval (for tests).
func (r *Runner) SetReloadInterval(d time.Duration) {
	r.mu.Lock()
	if d > 0 {
		r.reloadInterval = d
	}
	r.mu.Unlock()
}

// LoadJobs reads enabled script jobs from jobsPath.
func LoadJobs(jobsPath string) ([]Job, error) {
	raw, err := os.ReadFile(jobsPath)
	if err != nil {
		return nil, err
	}
	var jobs []Job
	if err := json.Unmarshal(raw, &jobs); err != nil {
		var wrapper struct {
			Jobs []Job `json:"jobs"`
		}
		if err2 := json.Unmarshal(raw, &wrapper); err2 != nil {
			return nil, fmt.Errorf("parse cron jobs.json: %w", err)
		}
		jobs = wrapper.Jobs
	}
	var out []Job
	for _, j := range jobs {
		if !j.Enabled || strings.TrimSpace(j.Script) == "" {
			continue
		}
		if j.Repeat != nil && j.Repeat.Times != nil && *j.Repeat.Times > 0 && j.Repeat.Completed >= *j.Repeat.Times {
			continue
		}
		out = append(out, j)
	}
	return out, nil
}

// Start loads jobs, starts the scheduler + jobs.json live watcher, and runs until ctx is cancelled.
func (r *Runner) Start(ctx context.Context) (int, error) {
	count, err := r.reconcile(ctx, true)
	if err != nil {
		return 0, err
	}
	r.sched.Start()

	r.mu.Lock()
	interval := r.reloadInterval
	done := make(chan struct{})
	r.done = done
	r.mu.Unlock()

	go func() {
		defer close(done)
		ticker := time.NewTicker(interval)
		defer ticker.Stop()
		for {
			select {
			case <-ctx.Done():
				r.stopAllOnceTimers()
				stopCtx := r.sched.Stop()
				<-stopCtx.Done()
				return
			case <-ticker.C:
				r.touchHeartbeat(false)
				if _, err := r.reconcile(ctx, false); err != nil {
					log.Printf("cron reload error: %v", err)
				}
			}
		}
	}()
	return count, nil
}

// Wait blocks until the cron scheduler and in-flight jobs finish stopping or timeout elapses.
func (r *Runner) Wait(timeout time.Duration) {
	r.mu.Lock()
	done := r.done
	r.mu.Unlock()
	if done == nil {
		return
	}
	if timeout <= 0 {
		<-done
		return
	}
	select {
	case <-done:
	case <-time.After(timeout):
	}
}

func (r *Runner) stopAllOnceTimers() {
	r.mu.Lock()
	for id, t := range r.onceTimers {
		t.Stop()
		delete(r.onceTimers, id)
	}
	r.mu.Unlock()
}

func jobSignature(j Job) string {
	origin := ""
	if j.Origin != nil {
		origin = j.Origin.Platform + ":" + j.Origin.ChatID + ":" + j.Origin.ThreadID
	}
	repTimes := ""
	if j.Repeat != nil && j.Repeat.Times != nil {
		repTimes = strconv.Itoa(*j.Repeat.Times)
	}
	return strings.Join([]string{
		j.ID, j.Name, j.Script, j.Workdir, j.Deliver,
		j.Schedule.Kind, j.Schedule.Expr, strconv.Itoa(j.Schedule.Minutes), j.Schedule.RunAt,
		repTimes, origin,
	}, "|")
}

func (r *Runner) reconcile(ctx context.Context, force bool) (int, error) {
	info, err := os.Stat(r.jobsPath)
	if err != nil {
		return 0, err
	}

	r.mu.Lock()
	unchanged := !force && info.ModTime().Equal(r.lastMod) && info.Size() == r.lastSize
	r.mu.Unlock()
	if unchanged {
		return 0, nil
	}

	jobs, err := LoadJobs(r.jobsPath)
	if err != nil {
		return 0, err
	}

	r.mu.Lock()
	r.lastMod = info.ModTime()
	r.lastSize = info.Size()

	wanted := make(map[string]Job, len(jobs))
	wantedSigs := make(map[string]string, len(jobs))
	for _, j := range jobs {
		id := j.ID
		if id == "" {
			id = j.Name
		}
		wanted[id] = j
		wantedSigs[id] = jobSignature(j)
	}

	// Remove deleted, disabled, or modified jobs
	for id, oldSig := range r.jobSignatures {
		newSig, ok := wantedSigs[id]
		if !ok || newSig != oldSig {
			if eid, hasCron := r.cronEntries[id]; hasCron {
				r.sched.Remove(eid)
				delete(r.cronEntries, id)
			}
			if tm, hasOnce := r.onceTimers[id]; hasOnce {
				tm.Stop()
				delete(r.onceTimers, id)
			}
			delete(r.jobSignatures, id)
		}
	}

	activeCount := 0
	var staleOnceIDs []string
	for id, j := range wanted {
		if _, already := r.jobSignatures[id]; already {
			activeCount++
			continue
		}
		jobCopy := j
		jobID := id
		kind := strings.ToLower(strings.TrimSpace(jobCopy.Schedule.Kind))
		if kind == "once" {
			runAt, ok := parseRunAt(jobCopy.Schedule.RunAt, r.loc)
			if !ok {
				log.Printf("cron skip once job %s: invalid run_at %q", jobCopy.Name, jobCopy.Schedule.RunAt)
				continue
			}
			delay := time.Until(runAt)
			if delay < -time.Duration(oneShotGraceSeconds)*time.Second {
				log.Printf("cron skip stale once job %s (%s)", jobCopy.Name, jobCopy.Schedule.RunAt)
				r.jobSignatures[jobID] = wantedSigs[jobID]
				staleOnceIDs = append(staleOnceIDs, jobID)
				continue
			}
			if delay < 0 {
				delay = 10 * time.Millisecond
			}
			tm := time.AfterFunc(delay, func() {
				if ctx.Err() != nil {
					return
				}
				r.executeOnceJob(ctx, jobID, jobCopy)
			})
			r.onceTimers[jobID] = tm
			r.jobSignatures[jobID] = wantedSigs[jobID]
			activeCount++
			log.Printf("cron scheduled once job=%s id=%s at=%s", jobCopy.Name, jobID, runAt.Format(time.RFC3339))
			continue
		}

		spec, ok := cronSpec(jobCopy)
		if !ok {
			continue
		}
		eid, addErr := r.sched.AddFunc(spec, func() {
			r.executeRecurringJob(ctx, jobID, jobCopy)
		})
		if addErr != nil {
			log.Printf("cron skip job %s (%s): %v", jobCopy.Name, spec, addErr)
			continue
		}
		r.cronEntries[jobID] = eid
		r.jobSignatures[jobID] = wantedSigs[jobID]
		activeCount++
	}
	r.mu.Unlock()
	if len(staleOnceIDs) > 0 {
		r.markOnceMissed(staleOnceIDs)
	}
	return activeCount, nil
}

func (r *Runner) executeOnceJob(ctx context.Context, jobID string, job Job) {
	r.mu.Lock()
	delete(r.onceTimers, jobID)
	r.mu.Unlock()

	ran, err := r.runProtected(ctx, jobID, job)
	if ran {
		_ = r.persistJobCompletion(jobID, true, err)
	}
	r.mu.Lock()
	delete(r.jobSignatures, jobID)
	r.mu.Unlock()
}

func (r *Runner) executeRecurringJob(ctx context.Context, jobID string, job Job) {
	ran, err := r.runProtected(ctx, jobID, job)
	if !ran {
		return
	}
	if job.Repeat != nil && job.Repeat.Times != nil && *job.Repeat.Times > 0 {
		exhausted := r.persistJobCompletion(jobID, false, err)
		if exhausted {
			r.mu.Lock()
			if eid, ok := r.cronEntries[jobID]; ok {
				r.sched.Remove(eid)
				delete(r.cronEntries, jobID)
			}
			delete(r.jobSignatures, jobID)
			r.mu.Unlock()
		}
	}
}

func (r *Runner) persistJobCompletion(jobID string, forceComplete bool, runErr error) bool {
	nowStr := time.Now().In(r.loc).Format(time.RFC3339Nano)
	status := "ok"
	var errText any
	if runErr != nil {
		status = "error"
		errText = redact.RedactSensitive(runErr.Error())
	}
	exhausted := false
	_ = withJobsLock(r.jobsPath, func() error {
		entries, wrapped, err := readRawJobsDoc(r.jobsPath)
		if err != nil {
			return err
		}
		changed := false
		for _, entry := range entries {
			if id, _ := entry["id"].(string); id == jobID {
				entry["last_run_at"] = nowStr
				entry["last_status"] = status
				entry["last_error"] = errText

				nextCompleted := 1
				var repeatTimes int
				if rep, ok := entry["repeat"].(map[string]any); ok {
					cur, _ := rep["completed"].(float64)
					nextCompleted = int(cur) + 1
					rep["completed"] = nextCompleted
					if tVal, ok := rep["times"].(float64); ok {
						repeatTimes = int(tVal)
					}
				}
				if forceComplete || (repeatTimes > 0 && nextCompleted >= repeatTimes) {
					entry["enabled"] = false
					entry["state"] = "completed"
					entry["next_run_at"] = nil
					exhausted = true
				}
				changed = true
				break
			}
		}
		if !changed {
			return nil
		}
		// Do not overwrite r.lastMod/r.lastSize here so any concurrent external
		// edits to jobs.json (e.g. `agy-tg cron create`) are picked up cleanly
		// on the next reconcile tick.
		return writeRawJobsDocAtomic(r.jobsPath, entries, wrapped)
	})
	return exhausted
}

func (r *Runner) markOnceMissed(jobIDs []string) {
	target := make(map[string]struct{}, len(jobIDs))
	for _, id := range jobIDs {
		target[id] = struct{}{}
	}
	_ = withJobsLock(r.jobsPath, func() error {
		entries, wrapped, err := readRawJobsDoc(r.jobsPath)
		if err != nil {
			return err
		}
		changed := false
		for _, entry := range entries {
			if id, _ := entry["id"].(string); id != "" {
				if _, hit := target[id]; hit {
					entry["enabled"] = false
					entry["state"] = "missed"
					entry["next_run_at"] = nil
					entry["last_error"] = "missed one-shot window (>300s stale)"
					changed = true
				}
			}
		}
		if !changed {
			return nil
		}
		return writeRawJobsDocAtomic(r.jobsPath, entries, wrapped)
	})
}

func (r *Runner) runProtected(ctx context.Context, jobID string, job Job) (bool, error) {
	r.mu.Lock()
	if r.activeJobs[jobID] {
		r.mu.Unlock()
		log.Printf("cron skip overlap job=%s id=%s", job.Name, jobID)
		return false, nil
	}
	r.activeJobs[jobID] = true
	r.mu.Unlock()

	defer func() {
		r.mu.Lock()
		delete(r.activeJobs, jobID)
		r.mu.Unlock()
	}()

	err := r.RunOne(ctx, job)
	if err == nil {
		r.touchHeartbeat(true)
	}
	return true, err
}

func writeAtomicFile(target string, data []byte) error {
	dir := filepath.Dir(target)
	tmp, err := os.CreateTemp(dir, "."+filepath.Base(target)+".tmp-*")
	if err != nil {
		return err
	}
	tmpName := tmp.Name()
	if _, err := tmp.Write(data); err != nil {
		_ = tmp.Close()
		_ = os.Remove(tmpName)
		return err
	}
	if err := tmp.Close(); err != nil {
		_ = os.Remove(tmpName)
		return err
	}
	if err := os.Chmod(tmpName, 0o600); err != nil {
		_ = os.Remove(tmpName)
		return err
	}
	if err := os.Rename(tmpName, target); err != nil {
		_ = os.Remove(tmpName)
		return err
	}
	return nil
}

func (r *Runner) touchHeartbeat(success bool) {
	dir := filepath.Dir(r.jobsPath)
	val := []byte(fmt.Sprintf("%.6f", float64(time.Now().UnixNano())/1e9))
	_ = writeAtomicFile(filepath.Join(dir, "ticker_heartbeat"), val)
	if success {
		_ = writeAtomicFile(filepath.Join(dir, "ticker_last_success"), val)
	}
}

// RunOne executes a single script job and delivers non-empty stdout to Telegram
// when deliver is "telegram" or "origin".
func (r *Runner) RunOne(ctx context.Context, job Job) error {
	scriptPath := job.Script
	if !filepath.IsAbs(scriptPath) {
		scriptPath = filepath.Join(r.scriptsDir, scriptPath)
	}
	if _, err := os.Stat(scriptPath); err != nil {
		log.Printf("cron job=%s missing_script=%s err=%v", job.Name, scriptPath, err)
		return fmt.Errorf("cron script missing %s: %w", scriptPath, err)
	}

	t0 := time.Now()
	tctx, cancel := context.WithTimeout(ctx, 5*time.Minute)
	defer cancel()

	var cmd *exec.Cmd
	if strings.HasSuffix(scriptPath, ".py") {
		cmd = exec.CommandContext(tctx, cronPythonCmd(), scriptPath)
	} else {
		cmd = exec.CommandContext(tctx, "bash", scriptPath)
	}
	configureCronCmd(cmd)
	if job.Workdir != "" {
		cmd.Dir = job.Workdir
	} else if r.homeDir != "" {
		cmd.Dir = r.homeDir
	}
	env := os.Environ()
	if r.homeDir != "" {
		env = SetEnv(env, "HOME", r.homeDir)
		env = SetEnv(env, "HERMES_HOME", filepath.Join(r.homeDir, ".hermes"))
	}
	cmd.Env = env

	stdout := &cappedBuffer{limit: maxCronOutputBytes}
	stderr := &cappedBuffer{limit: maxCronOutputBytes}
	cmd.Stdout = stdout
	cmd.Stderr = stderr
	err := cmd.Run()

	out := strings.TrimSpace(stdout.String())
	if err != nil {
		errTail := redact.RedactSensitive(strings.TrimSpace(stderr.String()))
		if runes := []rune(errTail); len(runes) > 512 {
			errTail = string(runes[:512]) + "…"
		}
		log.Printf("cron job=%s status=error elapsed=%s err=%s stderr=%s", job.Name, time.Since(t0).Round(time.Millisecond), redact.RedactSensitive(err.Error()), errTail)
		return err
	}

	deliver := strings.ToLower(strings.TrimSpace(job.Deliver))
	shouldDeliver := deliver == "telegram" || deliver == "origin"
	if out != "" && shouldDeliver && r.sender != nil && job.Origin != nil && job.Origin.Platform == "telegram" && job.Origin.ChatID != "" {
		if _, sendErr := r.sender.SendMessage(ctx, job.Origin.ChatID, job.Origin.ThreadID, out, true, true); sendErr != nil {
			log.Printf("cron job=%s status=delivery_error elapsed=%s err=%v", job.Name, time.Since(t0).Round(time.Millisecond), sendErr)
			return sendErr
		}
		log.Printf("cron job=%s status=ok delivered=true bytes=%d elapsed=%s", job.Name, len(out), time.Since(t0).Round(time.Millisecond))
		return nil
	}
	log.Printf("cron job=%s status=ok delivered=false bytes=%d elapsed=%s", job.Name, len(out), time.Since(t0).Round(time.Millisecond))
	return nil
}

func cronSpec(j Job) (string, bool) {
	switch strings.ToLower(strings.TrimSpace(j.Schedule.Kind)) {
	case "cron":
		expr := strings.TrimSpace(j.Schedule.Expr)
		return expr, expr != ""
	case "interval":
		if j.Schedule.Minutes <= 0 {
			return "", false
		}
		return "@every " + strconv.Itoa(j.Schedule.Minutes) + "m", true
	default:
		return "", false
	}
}
