package streamcli

import (
	"context"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"
)

func TestArgs(t *testing.T) {
	got := Args("gemini-4-neon-high", "conv-123")
	joined := strings.Join(got, " ")
	for _, want := range []string{
		"--dangerously-skip-permissions",
		"--input-format stream-json",
		"--output-format stream-json",
		"--model gemini-4-neon-high",
		"--conversation conv-123",
	} {
		if !strings.Contains(joined, want) {
			t.Fatalf("Args missing %q in %q", want, joined)
		}
	}
	if strings.Contains(joined, "acp") {
		t.Fatalf("Args must NOT contain acp: %q", joined)
	}
}

func TestParseLine(t *testing.T) {
	// init
	ev, ok := ParseLine(`{"event":"init","conversation_id":"abc-123","init":{"model":"gemini-4-neon-high"}}`)
	if !ok || ev.Kind != EventInit || ev.ConversationID != "abc-123" {
		t.Fatalf("init parse failed: %+v ok=%v", ev, ok)
	}

	// tool ACTIVE with secret redaction
	ev, ok = ParseLine(`{"event":"step_update","step_update":{"conversation_id":"abc-123","step_index":3,"state":"ACTIVE","step_type":"tool","tool_name":"run_command","tool_info":{"name":"run_command","parameters":{"CommandLine":"curl https://api.telegram.org/bot123456789:AABBCCDDEEFFGGHHIIJJKKLLMMNNOO/getMe -H 'Authorization: Bearer sk-1234567890abcdef1234567890'"}}}}`)
	if !ok || ev.Kind != EventProgress || ev.StepIndex != 3 || ev.State != "ACTIVE" {
		t.Fatalf("tool progress parse failed: %+v ok=%v", ev, ok)
	}
	if !strings.HasPrefix(ev.Text, "💻 run_command: ") {
		t.Fatalf("unexpected tool progress text: %q", ev.Text)
	}
	if strings.Contains(ev.Text, "AABBCC") || strings.Contains(ev.Text, "sk-12345") {
		t.Fatalf("secret leaked in tool progress: %q", ev.Text)
	}

	// tool DONE ignored
	if _, ok := ParseLine(`{"event":"step_update","step_update":{"step_index":3,"state":"DONE","step_type":"tool","tool_name":"run_command"}}`); ok {
		t.Fatalf("tool DONE should be ignored")
	}

	// tool ERROR
	ev, ok = ParseLine(`{"event":"step_update","step_update":{"step_index":4,"state":"ERROR","step_type":"tool","tool_name":"read_file","tool_info":{"name":"read_file","error":"permission denied"}}}`)
	if !ok || ev.Kind != EventProgress || ev.State != "ERROR" || !strings.Contains(ev.Text, "❌ read_file gagal") {
		t.Fatalf("tool ERROR parse failed: %+v ok=%v", ev, ok)
	}

	// delta
	ev, ok = ParseLine(`{"event":"step_update","step_update":{"step_index":5,"state":"ACTIVE","step_type":"agent_response","text_delta":"Halo "}}`)
	if !ok || ev.Kind != EventDelta || ev.DeltaText != "Halo " {
		t.Fatalf("delta parse failed: %+v ok=%v", ev, ok)
	}

	// result
	ev, ok = ParseLine(`{"event":"result","result":{"conversation_id":"abc-123","status":"SUCCESS","response":"Selesai!"}}`)
	if !ok || ev.Kind != EventResult || ev.Status != "SUCCESS" || ev.Response != "Selesai!" || ev.ConversationID != "abc-123" {
		t.Fatalf("result parse failed: %+v ok=%v", ev, ok)
	}
}

func writeFakeStreamCLI(t *testing.T, script string) string {
	t.Helper()
	p := filepath.Join(t.TempDir(), "fake-agy.py")
	if err := os.WriteFile(p, []byte("#!/usr/bin/env python3\n"+script), 0o755); err != nil {
		t.Fatalf("write fake-agy: %v", err)
	}
	return p
}

func TestSessionMultiTurnQueueAndStop(t *testing.T) {
	fake := writeFakeStreamCLI(t, `
import json, sys, time

conv_id = "conv-fake-001"
turn = 0
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    msg = json.loads(line)
    turn += 1
    content = msg.get("message", {}).get("content", "")
    if turn == 1:
        print(json.dumps({"event": "init", "conversation_id": conv_id}), flush=True)
    if content == "SLOW":
        print(json.dumps({"event":"step_update","step_update":{"conversation_id":conv_id,"step_index":1,"state":"ACTIVE","step_type":"tool","tool_name":"run_command","tool_info":{"name":"run_command","parameters":{"CommandLine":"echo step1"}}}}), flush=True)
        # duplicate ACTIVE on same step_index should be deduped
        print(json.dumps({"event":"step_update","step_update":{"conversation_id":conv_id,"step_index":1,"state":"ACTIVE","step_type":"tool","tool_name":"run_command","tool_info":{"name":"run_command","parameters":{"CommandLine":"echo step1"}}}}), flush=True)
        time.sleep(0.25)
        print(json.dumps({"event":"result","result":{"conversation_id":conv_id,"status":"SUCCESS","response":"DONE_SLOW"}}), flush=True)
    elif content == "HANG":
        print(json.dumps({"event":"step_update","step_update":{"conversation_id":conv_id,"step_index":2,"state":"ACTIVE","step_type":"tool","tool_name":"run_command","tool_info":{"name":"run_command","parameters":{"CommandLine":"sleep 60"}}}}), flush=True)
        time.sleep(60)
    else:
        print(json.dumps({"event":"step_update","step_update":{"conversation_id":conv_id,"step_index":3,"state":"ACTIVE","step_type":"agent_response","text_delta":"ECHO:" + content}}), flush=True)
        print(json.dumps({"event":"result","result":{"conversation_id":conv_id,"status":"SUCCESS","response":""}}), flush=True)
`)

	var mu sync.Mutex
	var gotConvID string
	sess, err := Start(fake, t.TempDir(), "gemini-4-neon-high", "", func(cid string) {
		mu.Lock()
		gotConvID = cid
		mu.Unlock()
	})
	if err != nil {
		t.Fatalf("Start failed: %v", err)
	}
	defer sess.Kill()

	// Send turn 1 (slow) and immediately queue turn 2 while turn 1 is active
	h1, q1, err := sess.SendPrompt("SLOW")
	if err != nil || q1 {
		t.Fatalf("turn 1 unexpected: q=%v err=%v", q1, err)
	}
	h2, q2, err := sess.SendPrompt("SECOND")
	if err != nil || !q2 {
		t.Fatalf("turn 2 should be queued: q=%v err=%v", q2, err)
	}

	var prog1 []string
	for ev := range h1.Progress {
		prog1 = append(prog1, ev.Text)
	}
	if len(prog1) != 1 || !strings.Contains(prog1[0], "run_command") {
		t.Fatalf("expected 1 deduped progress event, got %v", prog1)
	}
	d1 := <-h1.Done
	if d1.Kind != TurnDone || d1.Response != "DONE_SLOW" || d1.ConversationID != "conv-fake-001" {
		t.Fatalf("turn 1 done mismatch: %+v", d1)
	}

	for range h2.Progress {
	}
	d2 := <-h2.Done
	if d2.Kind != TurnDone || d2.Response != "ECHO:SECOND" {
		t.Fatalf("turn 2 fallback delta response mismatch: %+v", d2)
	}

	mu.Lock()
	cid := gotConvID
	mu.Unlock()
	if cid != "conv-fake-001" || sess.ID() != "conv-fake-001" {
		t.Fatalf("onConvID callback failed: cb=%q id=%q", cid, sess.ID())
	}

	// Now test /agy stop on a hanging turn
	h3, _, err := sess.SendPrompt("HANG")
	if err != nil {
		t.Fatalf("turn 3 send failed: %v", err)
	}
	select {
	case <-h3.Progress:
	case <-time.After(3 * time.Second):
		t.Fatalf("timed out waiting for HANG progress")
	}
	sess.StopByUser()
	d3 := <-h3.Done
	if d3.Kind != TurnStopped {
		t.Fatalf("expected TurnStopped on StopByUser, got %+v", d3)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()
	sess.WaitUntilDead(ctx)
	if sess.IsAlive() {
		t.Fatalf("session should be dead after StopByUser")
	}
}

func TestParseLineAndSessionReasoningAndNarration(t *testing.T) {
	evThink, ok := ParseLine(`{"event":"step_update","step_update":{"step_index":1,"step_type":"thinking","thinking_delta":"Cek file config"}}`)
	if !ok || evThink.Kind != EventThinking || !evThink.ThinkingIsDelta || evThink.ThinkingText != "Cek file config" {
		t.Fatalf("thinking_delta parse mismatch: ok=%v ev=%+v", ok, evThink)
	}
	evDone, ok := ParseLine(`{"event":"step_update","step_update":{"step_index":2,"state":"DONE","step_type":"agent_response","duration_seconds":2.5,"usage":{"thinking_tokens":180}}}`)
	if !ok || evDone.Kind != EventStepDone || evDone.ThinkingTokens != 180 || evDone.DurationSec != 2.5 {
		t.Fatalf("EventStepDone parse mismatch: ok=%v ev=%+v", ok, evDone)
	}

	tmp := t.TempDir()
	bin := filepath.Join(tmp, "reason-agy")
	script := `#!/usr/bin/env python3
import json, sys
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    print(json.dumps({"event": "init", "conversation_id": "conv-reason-1"}), flush=True)
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 1, "step_type": "thinking", "thinking_delta": "Analisis "}}), flush=True)
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 1, "step_type": "thinking", "thinking_delta": "config.go"}}), flush=True)
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 2, "step_type": "agent_response", "state": "DONE", "text_delta": "Gw baca config dulu."}}), flush=True)
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 3, "step_type": "tool", "state": "ACTIVE", "tool_name": "read_file", "tool_info": {"name": "read_file", "parameters": {"Path": "config.go"}}}}), flush=True)
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 4, "step_type": "agent_response", "state": "DONE", "duration_seconds": 1.2, "usage": {"thinking_tokens": 90}}}), flush=True)
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 5, "step_type": "tool", "state": "ACTIVE", "tool_name": "grep_search", "tool_info": {"name": "grep_search", "parameters": {"Query": "Load"}}}}), flush=True)
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 6, "step_type": "agent_response", "state": "DONE", "text_delta": "Selesai.", "usage": {"thinking_tokens": 50}}}), flush=True)
    print(json.dumps({"event": "result", "result": {"conversation_id": "conv-reason-1", "status": "SUCCESS", "response": "Selesai."}}), flush=True)
`
	if err := os.WriteFile(bin, []byte(script), 0o755); err != nil {
		t.Fatal(err)
	}
	sess, err := Start(bin, tmp, "", "", nil)
	if err != nil {
		t.Fatal(err)
	}
	defer sess.Kill()

	if sess.WorkDir() != tmp {
		t.Fatalf("WorkDir = %q, want %q", sess.WorkDir(), tmp)
	}
	h, _, err := sess.SendPrompt("run")
	if err != nil {
		t.Fatal(err)
	}
	var events []TurnEvent
	for ev := range h.Progress {
		events = append(events, ev)
	}
	d := <-h.Done
	if d.Kind != TurnDone || d.Response != "Selesai." {
		t.Fatalf("unexpected done: %+v", d)
	}
	var sawDeltaThink, sawNarration, sawTokSummary, sawTool bool
	for _, ev := range events {
		if ev.Kind == TurnThinking && ev.IsDelta && strings.Contains(ev.Text, "Analisis config.go") {
			sawDeltaThink = true
		}
		if ev.Kind == TurnThinking && !ev.IsDelta && strings.Contains(ev.Text, "Gw baca config dulu.") {
			sawNarration = true
		}
		if ev.Kind == TurnThinking && !ev.IsDelta && strings.Contains(ev.Text, "90 tok") {
			sawTokSummary = true
		}
		if ev.Kind == TurnThinking && strings.Contains(ev.Text, "Selesai.") {
			t.Fatalf("final response must NOT leak into reasoning events: %v", ev)
		}
		if ev.Kind == TurnProgress && strings.Contains(ev.Text, "read_file") {
			sawTool = true
		}
	}
	if !sawDeltaThink || !sawNarration || !sawTokSummary || !sawTool {
		t.Fatalf("missing reasoning/tool events: delta=%v narr=%v tok=%v tool=%v events=%+v", sawDeltaThink, sawNarration, sawTokSummary, sawTool, events)
	}
}
