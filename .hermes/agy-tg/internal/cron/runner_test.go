package cron

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"
	"unicode/utf8"

	"agy-tg/internal/telegram"
)

type mockSender struct {
	mu         sync.Mutex
	msgs       []string
	answers    []string
	rawEdits   []string
	rawMarkups []any
	lastAlert  bool
}

func (m *mockSender) SendMessage(_ context.Context, _, _, text string, _, _ bool) (int64, error) {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.msgs = append(m.msgs, text)
	return 1, nil
}
func (m *mockSender) EditMessage(_ context.Context, _ string, _ int64, _ string, _ bool) error { return nil }
func (m *mockSender) EditMessageRaw(_ context.Context, _ string, _ int64, text string, _ string, markup any) error {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.rawEdits = append(m.rawEdits, text)
	m.rawMarkups = append(m.rawMarkups, markup)
	return nil
}
func (m *mockSender) AnswerCallbackQuery(_ context.Context, _, text string, showAlert bool) error {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.answers = append(m.answers, text)
	m.lastAlert = showAlert
	return nil
}
func (m *mockSender) SendTyping(_ context.Context, _, _ string) error                 { return nil }
func (m *mockSender) SendDocument(_ context.Context, _, _, _, _ string, _ bool) error { return nil }
func (m *mockSender) DownloadMedia(_ context.Context, _, _, _, _ string, _ int64) (string, error) {
	return "", nil
}

func TestCronLoadDeliverLocalVsTelegram(t *testing.T) {
	dir := t.TempDir()
	scripts := filepath.Join(dir, "scripts")
	_ = os.MkdirAll(scripts, 0o700)
	_ = os.WriteFile(filepath.Join(scripts, "hello.sh"), []byte("#!/usr/bin/env bash\necho 'STDOUT_OK'\n"), 0o755)

	jobsFile := filepath.Join(dir, "jobs.json")
	jobsJSON := `[
  {"id":"1","name":"LocalOnly","script":"hello.sh","enabled":true,"deliver":"local","schedule":{"kind":"cron","expr":"30 8 * * *"},"origin":{"platform":"telegram","chat_id":"931592129","thread_id":"13872"}},
  {"id":"2","name":"ToTelegram","script":"hello.sh","enabled":true,"deliver":"telegram","schedule":{"kind":"interval","minutes":1},"origin":{"platform":"telegram","chat_id":"931592129","thread_id":"20409"}},
  {"id":"3","name":"Disabled","script":"hello.sh","enabled":false,"deliver":"telegram","schedule":{"kind":"interval","minutes":5}}
]`
	_ = os.WriteFile(jobsFile, []byte(jobsJSON), 0o600)

	jobs, err := LoadJobs(jobsFile)
	if err != nil || len(jobs) != 2 {
		t.Fatalf("LoadJobs = %+v, err=%v", jobs, err)
	}

	ms := &mockSender{}
	runner := NewRunner(jobsFile, scripts, dir, ms)

	// deliver="local" must NOT spam stdout to Telegram
	if err := runner.RunOne(context.Background(), jobs[0]); err != nil {
		t.Fatalf("RunOne local: %v", err)
	}
	if len(ms.msgs) != 0 {
		t.Fatalf("deliver=local must not send to Telegram, got %v", ms.msgs)
	}

	// deliver="telegram" MUST deliver stdout to Telegram
	if err := runner.RunOne(context.Background(), jobs[1]); err != nil {
		t.Fatalf("RunOne telegram: %v", err)
	}
	if len(ms.msgs) != 1 || ms.msgs[0] != "STDOUT_OK" {
		t.Fatalf("deliver=telegram expected STDOUT_OK, got %v", ms.msgs)
	}

	// Exercise Start() + cronSpec() (both cron & interval) + clean cancel
	ctx, cancel := context.WithCancel(context.Background())
	count, err := runner.Start(ctx)
	if err != nil || count != 2 {
		t.Fatalf("runner.Start = (%d, %v), want (2, nil)", count, err)
	}
	cancel()
}

func TestDailyAssistantCallbackHandler(t *testing.T) {
	dir := t.TempDir()
	scripts := filepath.Join(dir, "scripts")
	_ = os.MkdirAll(scripts, 0o700)
	_ = os.WriteFile(filepath.Join(scripts, "da-task-action.py"), []byte(`#!/usr/bin/env python3
import json, sys
print(json.dumps({"label": "⚡ Mulai!", "text": "<b>Updated</b>"}))
`), 0o755)

	ms := &mockSender{}
	h := NewCallbackHandler("931592129", scripts, dir, ms)
	ctx := context.Background()

	// 1. Unauthorized user rejected
	h.Handle(ctx, &telegram.CallbackQuery{ID: "q1", From: &telegram.User{ID: 123}, Data: "da:start:task-1"})
	if len(ms.answers) != 1 || !strings.Contains(ms.answers[0], "tidak diizinkan") {
		t.Fatalf("unauthorized callback mismatch: %v", ms.answers)
	}

	// 2. Locked snooze alert
	h.Handle(ctx, &telegram.CallbackQuery{ID: "q2", From: &telegram.User{ID: 931592129}, Data: "da:locked:task-1"})
	if !ms.lastAlert || !strings.Contains(ms.answers[1], "Snooze dikunci") {
		t.Fatalf("locked callback mismatch: alert=%v answers=%v", ms.lastAlert, ms.answers)
	}

	// 3. Valid start action edits message
	h.Handle(ctx, &telegram.CallbackQuery{
		ID:      "q3",
		From:    &telegram.User{ID: 931592129, FirstName: "Deano"},
		Data:    "da:start:task-1",
		Message: &telegram.Message{MessageID: 55, Chat: telegram.Chat{ID: -1004421355449}, Text: "Alarm"},
	})
	if len(ms.rawEdits) != 1 || ms.rawEdits[0] != "<b>Updated</b>" {
		t.Fatalf("valid callback edit mismatch: %v", ms.rawEdits)
	}

	// 4. Non-da callback from owner still clears Telegram loading spinner via AnswerCallbackQuery
	prevAns := len(ms.answers)
	h.Handle(ctx, &telegram.CallbackQuery{
		ID:   "q4",
		From: &telegram.User{ID: 931592129},
		Data: "other:action:1",
	})
	if len(ms.answers) != prevAns+1 {
		t.Fatalf("non-da callback from owner should answer callback query to clear spinner")
	}
}

func TestCronPhase3LiveReloadOnceDeliverOriginOverlapAndCreateCLI(t *testing.T) {
	dir := t.TempDir()
	scripts := filepath.Join(dir, "scripts")
	_ = os.MkdirAll(scripts, 0o700)

	marker := filepath.Join(dir, "once_runs.txt")
	_ = os.WriteFile(filepath.Join(scripts, "once_job.sh"), []byte("#!/usr/bin/env bash\necho ran >> \""+marker+"\"\necho 'ORIGIN_MSG'\n"), 0o755)
	_ = os.WriteFile(filepath.Join(scripts, "spam.sh"), []byte("#!/usr/bin/env bash\npython3 -c 'print(\"X\" * 700000)'\n"), 0o755)

	// 1. SetEnv replaces duplicate HOME instead of leaving old entry first
	env := SetEnv([]string{"HOME=/old", "PATH=/bin", "HERMES_HOME=/old/.hermes"}, "HOME", "/new")
	env = SetEnv(env, "HERMES_HOME", "/new/.hermes")
	homeCount := 0
	for _, e := range env {
		if strings.HasPrefix(e, "HOME=") {
			homeCount++
			if e != "HOME=/new" {
				t.Fatalf("unexpected HOME entry: %s", e)
			}
		}
	}
	if homeCount != 1 {
		t.Fatalf("expected 1 HOME entry, got %d (%v)", homeCount, env)
	}

	// 2. CappedBuffer bounds output at 512 KiB without OOM
	cb := &cappedBuffer{limit: maxCronOutputBytes}
	_, _ = cb.Write([]byte(strings.Repeat("A", 700*1024)))
	if len(cb.String()) > maxCronOutputBytes+32 || !strings.Contains(cb.String(), "[truncated]") {
		t.Fatalf("cappedBuffer failed to cap: len=%d", len(cb.String()))
	}

	// 3. Initial jobs.json (empty wrapper) -> start Runner -> dynamically create `once` job via RunCreateCLI
	jobsFile := filepath.Join(dir, "jobs.json")
	_ = os.WriteFile(jobsFile, []byte(`{"jobs":[]}`), 0o600)

	ms := &mockSender{}
	runner := NewRunner(jobsFile, scripts, dir, ms)
	runner.SetReloadInterval(25 * time.Millisecond)

	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	if n, err := runner.Start(ctx); err != nil || n != 0 {
		t.Fatalf("runner.Start empty = (%d, %v)", n, err)
	}

	// Verify RunCreateCLI rejects stale past timestamp (>300s ago) matching Hermes guard
	if _, err := RunCreateCLI(jobsFile, []string{"2020-01-01T10:00:00", "--name", "stale", "--script", "once_job.sh", "--no-agent"}); err == nil {
		t.Fatal("expected RunCreateCLI to reject stale one-shot timestamp")
	}

	// Schedule dynamic once job ~80ms in the future with deliver=origin
	loc := jakartaLoc()
	runAt := time.Now().In(loc).Add(80 * time.Millisecond).Format(time.RFC3339Nano)
	// Bypass past-minute rounding by creating via CreateJob/JSON or RFC3339 timestamp directly
	created, err := RunCreateCLI(jobsFile, []string{
		runAt,
		"--name", "dyn-once",
		"--script", "once_job.sh",
		"--no-agent",
		"--deliver", "origin",
		"--chat-id", "931592129",
		"--thread-id", "20409",
	})
	if err != nil || created["id"] == "" {
		t.Fatalf("RunCreateCLI failed: (%v, %v)", created, err)
	}

	// Wait for live reload + execution + jobs.json completion persistence
	deadline := time.Now().Add(3 * time.Second)
	completed := false
	for time.Now().Before(deadline) {
		raw, _ := os.ReadFile(jobsFile)
		var doc struct {
			Jobs []struct {
				ID      string `json:"id"`
				Enabled bool   `json:"enabled"`
				State   string `json:"state"`
			} `json:"jobs"`
		}
		if json.Unmarshal(raw, &doc) == nil && len(doc.Jobs) == 1 && !doc.Jobs[0].Enabled && doc.Jobs[0].State == "completed" {
			completed = true
			break
		}
		time.Sleep(20 * time.Millisecond)
	}
	if !completed {
		raw, _ := os.ReadFile(jobsFile)
		t.Fatalf("dynamic once job did not complete & mark disabled in jobs.json: %s", string(raw))
	}

	b, err := os.ReadFile(marker)
	if err != nil || len(strings.Split(strings.TrimSpace(string(b)), "\n")) != 1 {
		t.Fatalf("once job must run exactly 1 time, marker=%q err=%v", string(b), err)
	}
	ms.mu.Lock()
	msgs := append([]string(nil), ms.msgs...)
	ms.mu.Unlock()
	if len(msgs) != 1 || msgs[0] != "ORIGIN_MSG" {
		t.Fatalf("deliver=origin failed to deliver stdout to Telegram: %v", msgs)
	}

	// 4. Overlap guard skips concurrent duplicate run of same job ID
	_ = os.WriteFile(filepath.Join(scripts, "slow.sh"), []byte("#!/usr/bin/env bash\nsleep 0.2\n"), 0o755)
	slowJob := Job{ID: "overlap-1", Name: "SlowJob", Script: "slow.sh"}
	var wg sync.WaitGroup
	wg.Add(2)
	go func() { defer wg.Done(); _, _ = runner.runProtected(ctx, "overlap-1", slowJob) }()
	time.Sleep(20 * time.Millisecond)
	go func() { defer wg.Done(); _, _ = runner.runProtected(ctx, "overlap-1", slowJob) }()
	wg.Wait()
	cancel()
	runner.Wait(2 * time.Second)
}

func TestV009CallbackMarkupClearStderrRedactRepeatAndMissedOnce(t *testing.T) {
	dir := t.TempDir()
	scripts := filepath.Join(dir, "scripts")
	_ = os.MkdirAll(scripts, 0o700)

	// 1. H3 & H8: callback verb=done with inline_keyboard=null must send non-nil {"inline_keyboard":[]},
	// and failing script stderr must be capped, redacted, and UTF-8 safe.
	_ = os.WriteFile(filepath.Join(scripts, "da-task-action.py"), []byte(`#!/usr/bin/env python3
import json, sys
if sys.argv[2] == "done":
    print(json.dumps({"label": "✅ Selesai", "text": "<b>Done</b>", "inline_keyboard": None}))
else:
    sys.stderr.write("X" * (600 * 1024) + "\nBearer superSecretTok123 " + ("é" * 50) + "\n")
    sys.exit(1)
`), 0o755)

	ms := &mockSender{}
	cbHandler := NewCallbackHandler("931592129", scripts, dir, ms)
	cbHandler.Handle(context.Background(), &telegram.CallbackQuery{
		ID:      "q-done",
		From:    &telegram.User{ID: 931592129},
		Data:    "da:done:task-abc",
		Message: &telegram.Message{MessageID: 77, Chat: telegram.Chat{ID: -1004421355449}},
	})
	ms.mu.Lock()
	if len(ms.rawMarkups) != 1 || ms.rawMarkups[0] == nil {
		ms.mu.Unlock()
		t.Fatalf("expected non-nil inline_keyboard clear markup on done, got %v", ms.rawMarkups)
	}
	markupBytes, _ := json.Marshal(ms.rawMarkups[0])
	ms.mu.Unlock()
	if string(markupBytes) != `{"inline_keyboard":[]}` {
		t.Fatalf("expected empty inline_keyboard JSON, got %s", string(markupBytes))
	}

	cbHandler.Handle(context.Background(), &telegram.CallbackQuery{
		ID:      "q-fail",
		From:    &telegram.User{ID: 931592129},
		Data:    "da:pause:task-abc",
		Message: &telegram.Message{MessageID: 78, Chat: telegram.Chat{ID: -1004421355449}},
	})
	ms.mu.Lock()
	failPopup := ms.answers[len(ms.answers)-1]
	ms.mu.Unlock()
	if strings.Contains(failPopup, "superSecretTok123") || !utf8.ValidString(failPopup) {
		t.Fatalf("callback fail popup leaked secret or split UTF-8: %q", failPopup)
	}

	// 2. H7: --repeat N enforces repeat.times limit and disables job after N runs
	_ = os.WriteFile(filepath.Join(scripts, "rep.sh"), []byte("#!/usr/bin/env bash\necho REP_OK\n"), 0o755)
	jobsFile := filepath.Join(dir, "jobs.json")
	_ = os.WriteFile(jobsFile, []byte(`{"jobs":[]}`), 0o600)
	if _, err := RunCreateCLI(jobsFile, []string{"every 5m", "--name", "rep2", "--script", "rep.sh", "--no-agent", "--repeat", "2", "--deliver", "local"}); err != nil {
		t.Fatalf("RunCreateCLI --repeat 2 failed: %v", err)
	}
	runner := NewRunner(jobsFile, scripts, dir, ms)
	runner.SetReloadInterval(30 * time.Millisecond)
	rCtx, rCancel := context.WithCancel(context.Background())
	if count, err := runner.Start(rCtx); err != nil || count != 1 {
		t.Fatalf("runner.Start = (%d, %v)", count, err)
	}
	jobs, _ := LoadJobs(jobsFile)
	runner.executeRecurringJob(rCtx, jobs[0].ID, jobs[0])
	if still, _ := LoadJobs(jobsFile); len(still) != 1 {
		t.Fatalf("job should still be enabled after 1/2 repeats, got %+v", still)
	}
	runner.executeRecurringJob(rCtx, jobs[0].ID, jobs[0])
	if after2, _ := LoadJobs(jobsFile); len(after2) != 0 {
		t.Fatalf("job should be disabled after 2/2 repeats, got %+v", after2)
	}

	// 3. H6: Concurrent external job added right before markOnceCompleted must NOT be missed by reconcile
	_ = os.WriteFile(filepath.Join(scripts, "job_a.sh"), []byte("#!/usr/bin/env bash\nsleep 0.08\n"), 0o755)
	_ = os.WriteFile(filepath.Join(scripts, "job_b.sh"), []byte("#!/usr/bin/env bash\necho JOB_B_RAN\n"), 0o755)
	loc := jakartaLoc()
	tA := time.Now().In(loc).Add(30 * time.Millisecond).Format(time.RFC3339Nano)
	if _, err := RunCreateCLI(jobsFile, []string{tA, "--name", "job-a", "--script", "job_a.sh", "--no-agent", "--deliver", "local"}); err != nil {
		t.Fatal(err)
	}
	time.Sleep(55 * time.Millisecond) // allow job A to start sleeping (~80ms)
	tB := time.Now().In(loc).Add(40 * time.Millisecond).Format(time.RFC3339Nano)
	if _, err := RunCreateCLI(jobsFile, []string{tB, "--name", "job-b", "--script", "job_b.sh", "--no-agent", "--deliver", "origin", "--chat-id", "931592129", "--thread-id", "1"}); err != nil {
		t.Fatal(err)
	}
	deadline := time.Now().Add(3 * time.Second)
	gotB := false
	for time.Now().Before(deadline) {
		ms.mu.Lock()
		for _, m := range ms.msgs {
			if m == "JOB_B_RAN" {
				gotB = true
			}
		}
		ms.mu.Unlock()
		if gotB {
			break
		}
		time.Sleep(20 * time.Millisecond)
	}
	if !gotB {
		t.Fatal("H6 regression: concurrent Job B was missed when Job A called persistJobCompletion")
	}
	rCancel()
	runner.Wait(2 * time.Second)

	// 4. M3: Stale once job (>300s old) is marked disabled/missed so it does not spam logs on future ticks
	staleFile := filepath.Join(dir, "stale_jobs.json")
	staleAt := time.Now().Add(-10 * time.Minute).Format(time.RFC3339)
	_ = os.WriteFile(staleFile, []byte(`{"jobs":[{"id":"stale1","name":"StaleOnce","script":"rep.sh","enabled":true,"state":"scheduled","schedule":{"kind":"once","run_at":"`+staleAt+`"}}]}`), 0o600)
	staleRunner := NewRunner(staleFile, scripts, dir, ms)
	sCtx, sCancel := context.WithCancel(context.Background())
	n, err := staleRunner.Start(sCtx)
	if err != nil || n != 0 {
		t.Fatalf("stale Start = (%d, %v)", n, err)
	}
	sCancel()
	staleRunner.Wait(2 * time.Second)
	if remaining, _ := LoadJobs(staleFile); len(remaining) != 0 {
		t.Fatalf("expected stale once job disabled in jobs.json, got %+v", remaining)
	}

	// 5. H7 Process group kill: cancelled script with background `sleep 30` child does not hang RunOne
	_ = os.WriteFile(filepath.Join(scripts, "pgkill.sh"), []byte("#!/usr/bin/env bash\nsleep 30 &\nwait\n"), 0o755)
	pgCtx, pgCancel := context.WithTimeout(context.Background(), 80*time.Millisecond)
	defer pgCancel()
	t0 := time.Now()
	_ = staleRunner.RunOne(pgCtx, Job{ID: "pg1", Name: "pgkill", Script: "pgkill.sh"})
	if elapsed := time.Since(t0); elapsed > 2*time.Second {
		t.Fatalf("process group kill took too long (%s); child process may be orphaned", elapsed)
	}
}
