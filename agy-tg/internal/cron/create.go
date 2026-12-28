package cron

import (
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"time"

	robcron "github.com/robfig/cron/v3"
)

const oneShotGraceSeconds = 300

// SetEnv sets or replaces key=val in an environment slice without leaving duplicate keys.
func SetEnv(base []string, key, val string) []string {
	prefix := key + "="
	out := make([]string, 0, len(base)+1)
	replaced := false
	for _, entry := range base {
		if strings.HasPrefix(entry, prefix) {
			if !replaced {
				out = append(out, prefix+val)
				replaced = true
			}
			continue
		}
		out = append(out, entry)
	}
	if !replaced {
		out = append(out, prefix+val)
	}
	return out
}

func jakartaLoc() *time.Location {
	loc, err := time.LoadLocation("Asia/Jakarta")
	if err != nil {
		return time.FixedZone("WIB", 7*3600)
	}
	return loc
}

func withJobsLock(jobsPath string, fn func() error) error {
	dir := filepath.Dir(jobsPath)
	if err := os.MkdirAll(dir, 0o700); err != nil {
		return fmt.Errorf("create cron dir: %w", err)
	}
	lockPath := filepath.Join(dir, ".jobs.lock")
	f, err := os.OpenFile(lockPath, os.O_CREATE|os.O_RDWR, 0o600)
	if err != nil {
		return fmt.Errorf("open jobs lock: %w", err)
	}
	defer f.Close()
	if err := lockFile(f); err != nil {
		return fmt.Errorf("flock jobs: %w", err)
	}
	defer unlockFile(f)
	return fn()
}

func readRawJobsDoc(jobsPath string) (entries []map[string]any, wrapped bool, err error) {
	wrapped = true
	raw, err := os.ReadFile(jobsPath)
	if err != nil {
		if os.IsNotExist(err) {
			return nil, true, nil
		}
		return nil, true, err
	}
	trimmed := strings.TrimSpace(string(raw))
	if trimmed == "" {
		return nil, true, nil
	}
	if strings.HasPrefix(trimmed, "[") {
		if err := json.Unmarshal([]byte(trimmed), &entries); err != nil {
			return nil, false, err
		}
		return entries, false, nil
	}
	var doc map[string]any
	if err := json.Unmarshal([]byte(trimmed), &doc); err != nil {
		return nil, true, err
	}
	arrRaw, err := json.Marshal(doc["jobs"])
	if err != nil {
		return nil, true, err
	}
	if string(arrRaw) != "null" {
		if err := json.Unmarshal(arrRaw, &entries); err != nil {
			return nil, true, err
		}
	}
	return entries, true, nil
}

func writeRawJobsDocAtomic(jobsPath string, entries []map[string]any, wrapped bool) error {
	var payload any = entries
	if wrapped {
		if entries == nil {
			entries = []map[string]any{}
		}
		payload = map[string]any{"jobs": entries}
	}
	data, err := json.MarshalIndent(payload, "", "  ")
	if err != nil {
		return err
	}
	data = append(data, '\n')

	dir := filepath.Dir(jobsPath)
	tmp, err := os.CreateTemp(dir, ".jobs-*.tmp")
	if err != nil {
		return err
	}
	tmpName := tmp.Name()
	cleanup := true
	defer func() {
		if cleanup {
			_ = os.Remove(tmpName)
		}
	}()

	if _, err := tmp.Write(data); err != nil {
		_ = tmp.Close()
		return err
	}
	if err := tmp.Sync(); err != nil {
		_ = tmp.Close()
		return err
	}
	if err := tmp.Close(); err != nil {
		return err
	}
	if err := os.Chmod(tmpName, 0o600); err != nil {
		return err
	}
	if err := os.Rename(tmpName, jobsPath); err != nil {
		return err
	}
	cleanup = false
	return nil
}

// ParseSchedule parses Hermes-compatible schedule expressions:
// `every 5m`, `every 2h`, `30m`, `2h`, `0 9 * * *`, `2026-12-08T19:45:00`, or RFC3339.
func ParseSchedule(expr string, now time.Time) (map[string]any, error) {
	s := strings.TrimSpace(expr)
	if s == "" {
		return nil, errors.New("schedule expression is empty")
	}
	loc := jakartaLoc()
	if now.IsZero() {
		now = time.Now().In(loc)
	} else {
		now = now.In(loc)
	}
	lower := strings.ToLower(s)

	if strings.HasPrefix(lower, "every ") {
		mins, err := parseDurationMinutes(strings.TrimSpace(s[6:]))
		if err != nil || mins <= 0 {
			return nil, fmt.Errorf("invalid interval schedule: %q", s)
		}
		return map[string]any{
			"kind":    "interval",
			"minutes": mins,
			"display": fmt.Sprintf("every %dm", mins),
		}, nil
	}

	if mins, err := parseDurationMinutes(s); err == nil && mins > 0 {
		target := now.Add(time.Duration(mins) * time.Minute)
		return map[string]any{
			"kind":    "once",
			"run_at":  target.Format(time.RFC3339),
			"display": "once at " + target.Format("2006-01-02 15:04"),
		}, nil
	}

	fields := strings.Fields(s)
	if len(fields) == 5 {
		if _, err := robcron.ParseStandard(s); err == nil {
			return map[string]any{
				"kind":    "cron",
				"expr":    s,
				"display": s,
			}, nil
		}
	}

	if ts, ok := parseRunAt(s, loc); ok {
		if now.Sub(ts) > oneShotGraceSeconds*time.Second {
			return nil, fmt.Errorf("requested one-shot time %s is more than %ds in the past", s, oneShotGraceSeconds)
		}
		return map[string]any{
			"kind":    "once",
			"run_at":  ts.Format(time.RFC3339),
			"display": "once at " + ts.In(loc).Format("2006-01-02 15:04"),
		}, nil
	}

	return nil, fmt.Errorf("unsupported schedule format: %q", s)
}

func parseDurationMinutes(raw string) (int, error) {
	raw = strings.ToLower(strings.TrimSpace(raw))
	if strings.HasSuffix(raw, "m") {
		n, err := strconv.Atoi(strings.TrimSuffix(raw, "m"))
		return n, err
	}
	if strings.HasSuffix(raw, "h") {
		n, err := strconv.Atoi(strings.TrimSuffix(raw, "h"))
		return n * 60, err
	}
	return 0, errors.New("not a duration")
}

func parseRunAt(raw string, loc *time.Location) (time.Time, bool) {
	raw = strings.TrimSpace(raw)
	if raw == "" {
		return time.Time{}, false
	}
	for _, layout := range []string{time.RFC3339Nano, time.RFC3339} {
		if t, err := time.Parse(layout, raw); err == nil {
			return t.In(loc), true
		}
	}
	for _, layout := range []string{"2006-01-02T15:04:05", "2006-01-02T15:04", "2006-01-02 15:04:05", "2006-01-02 15:04"} {
		if t, err := time.ParseInLocation(layout, raw, loc); err == nil {
			return t, true
		}
	}
	return time.Time{}, false
}

// CreateJobOptions holds parameters for creating a job inside jobs.json.
type CreateJobOptions struct {
	Schedule string
	Name     string
	Script   string
	Prompt   string
	NoAgent  bool
	Deliver  string
	Workdir  string
	Repeat   int
	ChatID   string
	ThreadID string
}

// CreateJob appends a Hermes-compatible cron job atomically to jobsPath under .jobs.lock.
func CreateJob(jobsPath string, opts CreateJobOptions) (map[string]any, error) {
	loc := jakartaLoc()
	now := time.Now().In(loc)
	sched, err := ParseSchedule(opts.Schedule, now)
	if err != nil {
		return nil, err
	}
	script := strings.TrimSpace(opts.Script)
	if opts.NoAgent && script == "" {
		return nil, errors.New("--no-agent requires --script")
	}
	deliver := strings.TrimSpace(opts.Deliver)
	if deliver == "" {
		deliver = "local"
	}

	var rnd [6]byte
	_, _ = rand.Read(rnd[:])
	jobID := hex.EncodeToString(rnd[:])

	name := strings.TrimSpace(opts.Name)
	if name == "" {
		name = script
		if name == "" {
			name = "cron job"
		}
	}

	var nextRun any
	if ra, ok := sched["run_at"].(string); ok && ra != "" {
		nextRun = ra
	}
	var repeatTimes any
	if sched["kind"] == "once" {
		repeatTimes = 1
	} else if opts.Repeat > 0 {
		repeatTimes = opts.Repeat
	}

	var origin any
	if strings.TrimSpace(opts.ChatID) != "" {
		origin = map[string]any{
			"platform":  "telegram",
			"chat_id":   strings.TrimSpace(opts.ChatID),
			"thread_id": strings.TrimSpace(opts.ThreadID),
		}
	}
	var workdir any
	if w := strings.TrimSpace(opts.Workdir); w != "" {
		workdir = w
	}

	job := map[string]any{
		"id":                  jobID,
		"name":                name,
		"prompt":              opts.Prompt,
		"skills":              []any{},
		"skill":               nil,
		"model":               nil,
		"provider":            nil,
		"provider_snapshot":   nil,
		"model_snapshot":      nil,
		"base_url":            nil,
		"script":              script,
		"no_agent":            opts.NoAgent,
		"monitor_script":      nil,
		"monitor_url":         nil,
		"monitor_state":       nil,
		"context_from":        nil,
		"schedule":            sched,
		"schedule_display":    sched["display"],
		"repeat":              map[string]any{"times": repeatTimes, "completed": 0},
		"enabled":             true,
		"state":               "scheduled",
		"paused_at":           nil,
		"paused_reason":       nil,
		"created_at":          now.Format(time.RFC3339Nano),
		"next_run_at":         nextRun,
		"last_run_at":         nil,
		"last_status":         nil,
		"last_error":          nil,
		"last_delivery_error": nil,
		"failure_streak":      0,
		"deliver":             deliver,
		"origin":              origin,
		"enabled_toolsets":    nil,
		"workdir":             workdir,
		"fire_claim":          nil,
	}

	if err := withJobsLock(jobsPath, func() error {
		entries, wrapped, err := readRawJobsDoc(jobsPath)
		if err != nil {
			return err
		}
		entries = append(entries, job)
		return writeRawJobsDocAtomic(jobsPath, entries, wrapped)
	}); err != nil {
		return nil, err
	}
	return job, nil
}

// RunCreateCLI parses `agy-tg cron create <schedule> [flags]` arguments (supporting
// positional <schedule> anywhere, matching Python argparse behavior).
func RunCreateCLI(jobsPath string, args []string) (map[string]any, error) {
	var posSchedule string
	var flagArgs []string

	takesVal := map[string]bool{
		"--name": true, "--script": true, "--deliver": true, "--workdir": true,
		"--repeat": true, "--chat-id": true, "--thread-id": true, "--prompt": true,
	}
	for i := 0; i < len(args); i++ {
		a := args[i]
		if strings.HasPrefix(a, "-") {
			flagArgs = append(flagArgs, a)
			if !strings.Contains(a, "=") && takesVal[a] && i+1 < len(args) {
				i++
				flagArgs = append(flagArgs, args[i])
			}
			continue
		}
		if posSchedule == "" {
			posSchedule = a
		} else {
			flagArgs = append(flagArgs, a)
		}
	}

	fs := flag.NewFlagSet("cron create", flag.ContinueOnError)
	var opts CreateJobOptions
	fs.StringVar(&opts.Name, "name", "", "Job name")
	fs.StringVar(&opts.Script, "script", "", "Script path or filename")
	fs.StringVar(&opts.Prompt, "prompt", "", "Prompt text")
	fs.BoolVar(&opts.NoAgent, "no-agent", false, "Script-only job")
	fs.StringVar(&opts.Deliver, "deliver", "local", "Delivery target (local|telegram|origin)")
	fs.StringVar(&opts.Workdir, "workdir", "", "Working directory")
	fs.IntVar(&opts.Repeat, "repeat", 0, "Repeat count")
	fs.StringVar(&opts.ChatID, "chat-id", "", "Origin Telegram chat ID")
	fs.StringVar(&opts.ThreadID, "thread-id", "", "Origin Telegram thread ID")
	if err := fs.Parse(flagArgs); err != nil {
		return nil, err
	}
	if posSchedule == "" && fs.NArg() > 0 {
		posSchedule = fs.Arg(0)
	}
	if posSchedule == "" {
		return nil, errors.New("usage: agy-tg cron create <schedule> --name <name> --script <script> [--no-agent] [--deliver <target>]")
	}
	opts.Schedule = posSchedule
	return CreateJob(jobsPath, opts)
}
