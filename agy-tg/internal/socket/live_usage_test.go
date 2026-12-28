package socket

import (
	"context"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"agy-tg/internal/config"
	"agy-tg/internal/router"
	"agy-tg/internal/state"
)

type recordedEdit struct {
	Chat  string
	MsgID int64
	Text  string
}

type fakeTelegramSender struct {
	mu      sync.Mutex
	nextID  int64
	sends   []recordedEdit
	edits   []recordedEdit
	editErr error
}

func (f *fakeTelegramSender) SendMessage(_ context.Context, chatID, _ string, text string, _, _ bool) (int64, error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	if f.nextID == 0 {
		f.nextID = 1000
	}
	f.nextID++
	id := f.nextID
	f.sends = append(f.sends, recordedEdit{Chat: chatID, MsgID: id, Text: text})
	return id, nil
}

func (f *fakeTelegramSender) EditMessage(_ context.Context, chatID string, messageID int64, text string, _ bool) error {
	f.mu.Lock()
	defer f.mu.Unlock()
	if f.editErr != nil {
		return f.editErr
	}
	f.edits = append(f.edits, recordedEdit{Chat: chatID, MsgID: messageID, Text: text})
	return nil
}

func (f *fakeTelegramSender) EditMessageRaw(context.Context, string, int64, string, string, any) error {
	return nil
}
func (f *fakeTelegramSender) AnswerCallbackQuery(context.Context, string, string, bool) error {
	return nil
}
func (f *fakeTelegramSender) SendTyping(context.Context, string, string) error { return nil }
func (f *fakeTelegramSender) SendDocument(context.Context, string, string, string, string, bool) error {
	return nil
}
func (f *fakeTelegramSender) DownloadMedia(context.Context, string, string, string, string, int64) (string, error) {
	return "", nil
}

func (f *fakeTelegramSender) snapshotCounts() (int, int) {
	f.mu.Lock()
	defer f.mu.Unlock()
	return len(f.sends), len(f.edits)
}

func (f *fakeTelegramSender) lastEdit() (recordedEdit, bool) {
	f.mu.Lock()
	defer f.mu.Unlock()
	if len(f.edits) == 0 {
		return recordedEdit{}, false
	}
	return f.edits[len(f.edits)-1], true
}

func writeFakeUsageAgy(t *testing.T, stateFile string) string {
	t.Helper()
	p := filepath.Join(t.TempDir(), "fake-usage-agy.py")
	script := fmt.Sprintf(`#!/usr/bin/env python3
import json, sys, pathlib

args = sys.argv[1:]
if len(args) >= 2 and args[0] == "-p" and args[1] == "/usage":
    frac = float(pathlib.Path(%q).read_text().strip())
    out = {
        "status": "SUCCESS",
        "command": {
            "name": "usage",
            "data": {
                "groups": [{
                    "name": "Gemini Models",
                    "description": "Models within this group: Gemini 4 Neon",
                    "buckets": [
                        {"id": "5h", "window": "5h", "remaining_fraction": frac, "reset_time": "2026-12-12T10:00:00Z"}
                    ]
                }]
            }
        }
    }
    print(json.dumps(out))
    sys.exit(0)

conv_id = "conv-live-usage-001"
for i, line in enumerate(sys.stdin):
    line = line.strip()
    if not line:
        continue
    if i == 0:
        print(json.dumps({"event": "init", "conversation_id": conv_id}), flush=True)
    # Every prompt consumes 10%% quota in the state file.
    p = pathlib.Path(%q)
    cur = float(p.read_text().strip())
    p.write_text(f"{max(0.0, cur - 0.10):.2f}")
    print(json.dumps({"event": "result", "result": {"conversation_id": conv_id, "status": "SUCCESS", "response": "OK_PROMPT"}}), flush=True)
`, stateFile, stateFile)
	if err := os.WriteFile(p, []byte(script), 0o755); err != nil {
		t.Fatalf("write fake-usage-agy: %v", err)
	}
	return p
}

func TestLiveUsageLifecycleDiffOnlyPersistenceAndOff(t *testing.T) {
	dir := t.TempDir()
	fracFile := filepath.Join(dir, "frac.txt")
	if err := os.WriteFile(fracFile, []byte("0.90"), 0o600); err != nil {
		t.Fatal(err)
	}
	fakeBin := writeFakeUsageAgy(t, fracFile)

	dbPath := filepath.Join(dir, "state.json")
	sockPath := filepath.Join(dir, "router.sock")
	store, err := state.Open(dbPath)
	if err != nil {
		t.Fatal(err)
	}

	fakeTG := &fakeTelegramSender{}
	var nowUnix atomic.Int64
	baseTime := time.Date(2026, 12, 12, 7, 20, 0, 0, time.UTC) // 14:20 WIB
	nowUnix.Store(baseTime.Unix())

	cfg := config.Config{
		HomeDir:        dir,
		HermesDir:      dir,
		RuntimeDir:     dir,
		SocketPath:     sockPath,
		DBPath:         dbPath,
		CacheDir:       filepath.Join(dir, "cache"),
		AgyBinary:      fakeBin,
		OwnerID:        "931592129",
		AllowedChats:   map[string]struct{}{"-1004325835124": {}},
		TurnTimeout:    15 * time.Second,
		SessionIdleTTL: 5 * time.Minute,
	}
	srv := NewServer(cfg, store)
	nowFn := func() time.Time { return time.Unix(nowUnix.Load(), 0).UTC() }
	srv.usage.SetTestControls(10*time.Second, 30*time.Minute, nowFn)
	srv.usage.SetSender(fakeTG)

	ctx, cancel := context.WithCancel(context.Background())
	go func() { _ = srv.Serve(ctx) }()

	deadline := time.Now().Add(3 * time.Second)
	for time.Now().Before(deadline) {
		if _, err := os.Stat(sockPath); err == nil {
			break
		}
		time.Sleep(15 * time.Millisecond)
	}

	// 1. Trigger /agy usage -> sent directly by Go, socket returns steered silently.
	res := sendSockReq(t, sockPath, Request{
		Platform: "telegram", User: "931592129", Chat: "-1004325835124", Thread: "2", Message: "100", Text: "usage", Explicit: true,
	})
	if len(res) != 1 || res[0].Status != "steered" {
		t.Fatalf("expected direct usage to return steered, got %+v", res)
	}
	sends, edits := fakeTG.snapshotCounts()
	if sends != 1 || edits != 0 || !strings.Contains(fakeTG.sends[0].Text, "90% sisa") {
		t.Fatalf("unexpected initial send: sends=%d edits=%d %+v", sends, edits, fakeTG.sends)
	}

	// 2. Unchanged quota & same minute -> TickOnce sends 0 edits (diff-only!).
	srv.usage.TickOnce(ctx)
	_, editsAfterNoop := fakeTG.snapshotCounts()
	if editsAfterNoop != 0 {
		t.Fatalf("expected 0 edits when quota and minute unchanged, got %d", editsAfterNoop)
	}

	// 3. Running a prompt drops quota (90% -> 80%) and wakes live usage immediately!
	pRes := sendSockReq(t, sockPath, Request{
		Platform: "telegram", User: "931592129", Chat: "-1004325835124", Thread: "2", Message: "101", Text: "hello", Explicit: true,
	})
	if len(pRes) == 0 || pRes[len(pRes)-1].Text != "OK_PROMPT" {
		t.Fatalf("prompt failed: %+v", pRes)
	}
	waitEditDeadline := time.Now().Add(3 * time.Second)
	for time.Now().Before(waitEditDeadline) {
		if e, ok := fakeTG.lastEdit(); ok && strings.Contains(e.Text, "80% sisa") {
			break
		}
		time.Sleep(25 * time.Millisecond)
	}
	if e, ok := fakeTG.lastEdit(); !ok || !strings.Contains(e.Text, "80% sisa") {
		t.Fatalf("expected post-turn live usage edit to show 80%% sisa, got ok=%v %+v", ok, e)
	}

	// 4. Calling /agy usage again supersedes msg 1001 and creates msg 1002.
	res2 := sendSockReq(t, sockPath, Request{
		Platform: "telegram", User: "931592129", Chat: "-1004325835124", Thread: "2", Message: "102", Text: "usage", Explicit: true,
	})
	if len(res2) != 1 || res2[0].Status != "steered" {
		t.Fatalf("second /agy usage failed: %+v", res2)
	}
	sends2, _ := fakeTG.snapshotCounts()
	if sends2 != 2 {
		t.Fatalf("expected 2 sends, got %d", sends2)
	}
	if last, ok := fakeTG.lastEdit(); !ok || last.MsgID != 1001 || !strings.Contains(last.Text, "Snapshot digantikan") {
		t.Fatalf("expected old bubble 1001 to be marked superseded, got %+v", last)
	}

	// 5. Simulate restart: reload manager from SQLite -> restores active msg 1002.
	cancel()
	time.Sleep(80 * time.Millisecond)
	reloaded := router.NewLiveUsageManager(cfg, store, fakeTG)
	reloaded.SetTestControls(10*time.Second, 30*time.Minute, nowFn)
	if !reloaded.HasTargets() {
		t.Fatalf("expected live usage target to survive restart in state kv")
	}

	// 6. Idle > 30m retires bubble cleanly.
	nowUnix.Store(baseTime.Add(35 * time.Minute).Unix())
	reloaded.TickOnce(context.Background())
	if reloaded.HasTargets() {
		t.Fatalf("expected bubble to auto-pause after 30m idle")
	}
	if last, ok := fakeTG.lastEdit(); !ok || last.MsgID != 1002 || !strings.Contains(last.Text, "Live dijeda") {
		t.Fatalf("expected paused footer on 1002, got %+v", last)
	}

	// 7. Re-activate then stop with `/agy usage off` + test permanent deleted-message cleanup.
	nowUnix.Store(baseTime.Add(36 * time.Minute).Unix())
	handled, _, err := reloaded.Trigger(context.Background(), "-1004325835124", "2", "")
	if err != nil || !handled {
		t.Fatalf("reactivate trigger failed: handled=%v err=%v", handled, err)
	}
	_, msg, err := reloaded.Trigger(context.Background(), "-1004325835124", "2", "off")
	if err != nil || !strings.Contains(msg, "dihentikan") || reloaded.HasTargets() {
		t.Fatalf("/agy usage off failed: msg=%q err=%v hasTargets=%v", msg, err, reloaded.HasTargets())
	}

	// 8. Deleted Telegram message removes itself permanently on Bad Request.
	handled, _, err = reloaded.Trigger(context.Background(), "-1004325835124", "2", "")
	if err != nil || !handled {
		t.Fatal(err)
	}
	if err := os.WriteFile(fracFile, []byte("0.65"), 0o600); err != nil {
		t.Fatal(err)
	}
	fakeTG.mu.Lock()
	fakeTG.editErr = errors.New("telegram editMessageText failed (400): Bad Request: message to edit not found")
	fakeTG.mu.Unlock()
	reloaded.TickOnce(context.Background())
	if reloaded.HasTargets() {
		t.Fatalf("expected uneditable deleted bubble to be dropped cleanly")
	}

	_ = store.Close()
}
