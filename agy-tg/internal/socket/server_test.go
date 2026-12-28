package socket

import (
	"bufio"
	"context"
	"encoding/json"
	"net"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"

	"agy-tg/internal/config"
	"agy-tg/internal/state"
)

func sendSockReq(t *testing.T, sockPath string, req Request) []Response {
	t.Helper()
	conn, err := net.DialTimeout("unix", sockPath, 3*time.Second)
	if err != nil {
		t.Fatalf("dial unix %s: %v", sockPath, err)
	}
	defer conn.Close()
	b, _ := json.Marshal(req)
	if _, err := conn.Write(append(b, '\n')); err != nil {
		t.Fatalf("write req: %v", err)
	}
	var out []Response
	sc := bufio.NewScanner(conn)
	sc.Buffer(make([]byte, 64*1024), 2*1024*1024)
	for sc.Scan() {
		var r Response
		if err := json.Unmarshal(sc.Bytes(), &r); err != nil {
			t.Fatalf("unmarshal resp %q: %v", sc.Text(), err)
		}
		out = append(out, r)
	}
	return out
}

func startTestServer(t *testing.T, fakeBin string) (*Server, *state.Store, string, context.CancelFunc) {
	t.Helper()
	dir := t.TempDir()
	dbPath := filepath.Join(dir, "state.json")
	sockPath := filepath.Join(dir, "router.sock")
	store, err := state.Open(dbPath)
	if err != nil {
		t.Fatalf("open store: %v", err)
	}
	cfg := config.Config{
		HomeDir:        dir,
		HermesDir:      dir,
		RuntimeDir:     dir,
		SocketPath:     sockPath,
		DBPath:         dbPath,
		CacheDir:       filepath.Join(dir, "cache"),
		AgyBinary:      fakeBin,
		OwnerID:        "931592129",
		AllowedChats:   map[string]struct{}{"931592129": {}, "-1004325835124": {}},
		TurnTimeout:    15 * time.Second,
		SessionIdleTTL: 5 * time.Minute,
	}
	srv := NewServer(cfg, store)
	ctx, cancel := context.WithCancel(context.Background())
	go func() {
		_ = srv.Serve(ctx)
	}()

	deadline := time.Now().Add(3 * time.Second)
	for time.Now().Before(deadline) {
		if _, err := os.Stat(sockPath); err == nil {
			break
		}
		time.Sleep(20 * time.Millisecond)
	}
	return srv, store, sockPath, func() {
		cancel()
		time.Sleep(50 * time.Millisecond)
		_ = store.Close()
	}
}

func writeFakeAgy(t *testing.T) string {
	t.Helper()
	p := filepath.Join(t.TempDir(), "fake-agy.py")
	script := `#!/usr/bin/env python3
import json, sys, time

args = sys.argv[1:]
if "acp" in args:
    sys.stderr.write("FORBIDDEN ACP INVOKED\n")
    sys.exit(99)

resume_id = ""
for i, a in enumerate(args):
    if a == "--conversation" and i + 1 < len(args):
        resume_id = args[i + 1]

if resume_id == "stale-conv-id":
    sys.stderr.write('conversation "stale-conv-id" not found\n')
    print(json.dumps({"event":"result","result":{"status":"ERROR","error":'conversation "stale-conv-id" not found'}}), flush=True)
    sys.exit(1)

conv_id = resume_id or "conv-stream-001"
turn = 0
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    msg = json.loads(line)
    content = msg.get("message", {}).get("content", "")
    turn += 1
    if turn == 1:
        print(json.dumps({"event":"init","conversation_id":conv_id}), flush=True)
    if content == "SLOW":
        print(json.dumps({"event":"step_update","step_update":{"conversation_id":conv_id,"step_index":1,"state":"ACTIVE","step_type":"tool","tool_name":"run_command","tool_info":{"name":"run_command","parameters":{"CommandLine":"echo working"}}}}), flush=True)
        time.sleep(0.35)
        print(json.dumps({"event":"result","result":{"conversation_id":conv_id,"status":"SUCCESS","response":"SLOW_DONE"}}), flush=True)
    elif content == "HANG":
        print(json.dumps({"event":"step_update","step_update":{"conversation_id":conv_id,"step_index":2,"state":"ACTIVE","step_type":"tool","tool_name":"run_command","tool_info":{"name":"run_command","parameters":{"CommandLine":"sleep 60"}}}}), flush=True)
        time.sleep(60)
    else:
        print(json.dumps({"event":"result","result":{"conversation_id":conv_id,"status":"SUCCESS","response":"REPLY:" + content}}), flush=True)
`
	if err := os.WriteFile(p, []byte(script), 0o755); err != nil {
		t.Fatalf("write fake-agy: %v", err)
	}
	return p
}

func TestSocketCommandsStreamQueueStopAndStaleRetry(t *testing.T) {
	fake := writeFakeAgy(t)
	_, store, sockPath, cleanup := startTestServer(t, fake)
	defer cleanup()

	info, err := os.Stat(sockPath)
	if err != nil {
		t.Fatalf("stat sock: %v", err)
	}
	if perm := info.Mode().Perm(); perm != 0o600 {
		t.Fatalf("expected 0600 socket perm, got %o", perm)
	}

	// Unauthorized rejected
	res := sendSockReq(t, sockPath, Request{
		Platform: "telegram", User: "111", Chat: "931592129", Thread: "0", Message: "1", Text: "on", Explicit: true,
	})
	if len(res) != 1 || res[0].Status != "error" {
		t.Fatalf("unauthorized should error, got %+v", res)
	}

	// /agy on & duplicate dedup
	res = sendSockReq(t, sockPath, Request{
		Platform: "telegram", User: "931592129", Chat: "-1004325835124", Thread: "2", Message: "10", Text: "on", Explicit: true,
	})
	if len(res) != 1 || res[0].Status != "done" || !strings.Contains(res[0].Text, "AKTIF") {
		t.Fatalf("/agy on failed: %+v", res)
	}
	dup := sendSockReq(t, sockPath, Request{
		Platform: "telegram", User: "931592129", Chat: "-1004325835124", Thread: "2", Message: "10", Text: "on", Explicit: true,
	})
	if len(dup) != 1 || dup[0].Status != "duplicate" {
		t.Fatalf("duplicate dedup failed: %+v", dup)
	}

	// /agy model neon
	res = sendSockReq(t, sockPath, Request{
		Platform: "telegram", User: "931592129", Chat: "-1004325835124", Thread: "2", Message: "11", Text: "model neon", Explicit: true,
	})
	if len(res) != 1 || res[0].Status != "done" || !strings.Contains(res[0].Text, "gemini-4-neon-high") {
		t.Fatalf("/agy model neon failed: %+v", res)
	}

	// Seed a stale conversation ID to test automatic fresh retry
	if err := store.Record("931592129", "-1004325835124", "2", "stale-conv-id"); err != nil {
		t.Fatalf("seed stale conv: %v", err)
	}

	// Turn 1 (slow) + Turn 2 (queued mid-turn)
	var wg sync.WaitGroup
	var res1, res2 []Response
	wg.Add(2)
	go func() {
		defer wg.Done()
		res1 = sendSockReq(t, sockPath, Request{
			Platform: "telegram", User: "931592129", Chat: "-1004325835124", Thread: "2", Message: "12", Text: "SLOW", Explicit: false,
		})
	}()
	time.Sleep(150 * time.Millisecond)
	go func() {
		defer wg.Done()
		res2 = sendSockReq(t, sockPath, Request{
			Platform: "telegram", User: "931592129", Chat: "-1004325835124", Thread: "2", Message: "13", Text: "FOLLOWUP", Explicit: false,
		})
	}()
	wg.Wait()

	hasProg := false
	hasDone1 := false
	for _, r := range res1 {
		if r.Status == "progress" && strings.Contains(r.Text, "run_command") {
			hasProg = true
		}
		if r.Status == "done" && r.Text == "SLOW_DONE" {
			hasDone1 = true
		}
	}
	if !hasProg || !hasDone1 {
		t.Fatalf("turn 1 missing progress or done: %+v", res1)
	}

	hasDone2 := false
	for _, r := range res2 {
		if r.Status == "done" && r.Text == "REPLY:FOLLOWUP" {
			hasDone2 = true
		}
	}
	if !hasDone2 {
		t.Fatalf("turn 2 queued response mismatch: %+v", res2)
	}

	// /agy status should report warm stream-json (never ACP)
	st := sendSockReq(t, sockPath, Request{
		Platform: "telegram", User: "931592129", Chat: "-1004325835124", Thread: "2", Message: "14", Text: "status", Explicit: true,
	})
	if len(st) != 1 || !strings.Contains(st[0].Text, "stream-json siap") || strings.Contains(strings.ToUpper(st[0].Text), "ACP") {
		t.Fatalf("unexpected /agy status: %+v", st)
	}

	// Hanging turn + /agy stop
	hangDone := make(chan []Response, 1)
	go func() {
		hangDone <- sendSockReq(t, sockPath, Request{
			Platform: "telegram", User: "931592129", Chat: "-1004325835124", Thread: "2", Message: "15", Text: "HANG", Explicit: false,
		})
	}()
	time.Sleep(180 * time.Millisecond)
	stopRes := sendSockReq(t, sockPath, Request{
		Platform: "telegram", User: "931592129", Chat: "-1004325835124", Thread: "2", Message: "16", Text: "stop", Explicit: true,
	})
	if len(stopRes) != 1 || stopRes[0].Status != "done" || !strings.Contains(stopRes[0].Text, "stop") {
		t.Fatalf("/agy stop failed: %+v", stopRes)
	}
	hRes := <-hangDone
	last := hRes[len(hRes)-1]
	if last.Status != "steered" {
		t.Fatalf("expected stopped turn to end with status=steered, got %+v", hRes)
	}

	// /agy off returns cleanly
	offRes := sendSockReq(t, sockPath, Request{
		Platform: "telegram", User: "931592129", Chat: "-1004325835124", Thread: "2", Message: "17", Text: "off", Explicit: true,
	})
	if len(offRes) != 1 || !strings.Contains(offRes[0].Text, "Hermes") {
		t.Fatalf("/agy off failed: %+v", offRes)
	}
	enabled, _ := store.IsEnabled("931592129", "-1004325835124", "2")
	if enabled {
		t.Fatalf("topic should be disabled after /agy off")
	}
}
