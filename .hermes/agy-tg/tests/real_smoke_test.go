//go:build smoke

package tests

import (
	"context"
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"agy-tg/internal/hook"
	"agy-tg/internal/router"
	"agy-tg/internal/state"
	"agy-tg/internal/streamcli"
)

func TestHookExactParityWithPythonScript(t *testing.T) {
	pyOut, err := exec.Command("python3", "/home/agentops/.gemini/config/plugins/ujang-persona/scripts/load_hermes_ujang.py").Output()
	if err != nil {
		t.Fatalf("python hook failed: %v", err)
	}
	goOut, err := hook.BuildSessionStartJSON("/home/agentops/.hermes")
	if err != nil {
		t.Fatalf("go hook failed: %v", err)
	}

	var pyObj, goObj map[string]any
	if err := json.Unmarshal(pyOut, &pyObj); err != nil {
		t.Fatalf("unmarshal py: %v", err)
	}
	if err := json.Unmarshal(goOut, &goObj); err != nil {
		t.Fatalf("unmarshal go: %v", err)
	}

	pyMsg, _ := pyObj["injectSteps"].([]any)[0].(map[string]any)["systemMessage"].(map[string]any)["systemMessage"].(string)
	goMsg, _ := goObj["injectSteps"].([]any)[0].(map[string]any)["systemMessage"].(map[string]any)["systemMessage"].(string)

	for _, section := range []string{
		"NATIVE UJANG PERSONA BOOTSTRAP",
		"=== ~/.hermes/SOUL.md ===",
		"=== ~/.hermes/memories/USER.md ===",
		"=== ~/.hermes/memories/MEMORY.md ===",
		"=== ~/.hermes/skills (INDEX) ===",
	} {
		pyIdx := strings.Index(pyMsg, section)
		goIdx := strings.Index(goMsg, section)
		if pyIdx < 0 || goIdx < 0 {
			t.Fatalf("missing section %q: py=%d go=%d", section, pyIdx, goIdx)
		}
		if section == "=== ~/.hermes/SOUL.md ===" {
			if pyMsg[pyIdx:] != goMsg[goIdx:] {
				t.Fatalf("injected file/skills content diverged from python hook!")
			}
		}
	}
	if !strings.Contains(goMsg, "sessions.sqlite") {
		t.Fatalf("hook header should reference sessions.sqlite")
	}
}

func TestRealLiveStateFileCompatibility(t *testing.T) {
	liveState := "/home/agentops/.hermes/agy-tg/runtime/state.json"
	if _, err := os.Stat(liveState); err != nil {
		t.Skip("live state.json not present yet (JSON store mode)")
	}

	tmpState := filepath.Join(t.TempDir(), "state-copy.json")
	raw, err := os.ReadFile(liveState)
	if err != nil {
		t.Fatalf("read live state: %v", err)
	}
	if err := os.WriteFile(tmpState, raw, 0o600); err != nil {
		t.Fatalf("copy live state: %v", err)
	}

	st, err := state.Open(tmpState)
	if err != nil {
		t.Fatalf("state.Open live copy: %v", err)
	}
	defer st.Close()

	sessions, _ := st.Sessions("931592129", "-1004325835124", "2")
	cur, _ := st.Current("931592129", "-1004325835124", "2")
	t.Logf("Live JSON state verified: active=%s total_sessions=%d", cur, len(sessions))
}

func TestRealAgyUsage(t *testing.T) {
	agyBin := "/usr/local/bin/agy"
	if _, err := os.Stat(agyBin); err != nil {
		t.Skip("agy binary missing")
	}

	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	usage, err := router.RunUsage(ctx, agyBin, "/home/agentops")
	if err != nil || strings.TrimSpace(usage) == "" {
		t.Fatalf("RunUsage failed: %v (%q)", err, usage)
	}
	t.Logf("Real /usage OK (%d chars)", len(usage))
}

// TestRealNonACPStreamCLISmoke verifies persistent non-ACP `agy --input-format stream-json
// --output-format stream-json`: live tool progress streaming, multi-turn warm process,
// process kill, and `--conversation` resume continuity.
func TestRealNonACPStreamCLISmoke(t *testing.T) {
	agyBin := "/usr/local/bin/agy"
	if _, err := os.Stat(agyBin); err != nil {
		t.Skip("agy binary missing")
	}

	sess, err := streamcli.Start(agyBin, "/home/agentops", "gemini-4-neon-high", "", nil)
	if err != nil {
		t.Fatalf("streamcli.Start failed: %v", err)
	}

	// Turn 1: trigger real tool call (`echo NONACP_TOOL_OK`) + remember codeword
	h1, q1, err := sess.SendPrompt("Run `echo NONACP_TOOL_OK` using run_command, remember the codeword FALCON_9918, and reply ONLY with TURN1_OK.")
	if err != nil || q1 {
		sess.Kill()
		t.Fatalf("Turn 1 send failed: q=%v err=%v", q1, err)
	}

	var progs []string
	var d1 streamcli.TurnEvent
	timer := time.NewTimer(90 * time.Second)
	defer timer.Stop()
	progCh := h1.Progress
loop1:
	for {
		select {
		case <-timer.C:
			sess.Kill()
			t.Fatal("timeout waiting for non-ACP Turn 1")
		case p, ok := <-progCh:
			if !ok {
				progCh = nil
				continue
			}
			progs = append(progs, p.Text)
			t.Logf("Non-ACP live tool progress: %s", p.Text)
		case d1 = <-h1.Done:
			break loop1
		}
	}
	for p := range h1.Progress {
		progs = append(progs, p.Text)
	}
	if d1.Kind != streamcli.TurnDone || !strings.Contains(d1.Response, "TURN1_OK") {
		sess.Kill()
		t.Fatalf("Non-ACP Turn 1 unexpected: %+v", d1)
	}
	if len(progs) == 0 {
		sess.Kill()
		t.Fatalf("expected live tool progress event from stream-json, got none")
	}
	convID := sess.ID()
	if convID == "" {
		sess.Kill()
		t.Fatalf("expected non-empty conversation ID after Turn 1")
	}
	t.Logf("Non-ACP Turn 1 OK: convID=%s progs=%d", convID, len(progs))

	// Kill warm process, then verify `--conversation <convID>` resume continuity
	sess.Kill()
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	sess.WaitUntilDead(ctx)

	resumed, err := streamcli.Start(agyBin, "/home/agentops", "gemini-4-neon-high", convID, nil)
	if err != nil {
		t.Fatalf("streamcli.Start(resume) failed: %v", err)
	}
	defer resumed.Kill()

	h2, _, err := resumed.SendPrompt("What exact codeword did I ask you to remember? Reply ONLY with the codeword.")
	if err != nil {
		t.Fatalf("Turn 2 send failed: %v", err)
	}
	select {
	case d2 := <-h2.Done:
		t.Logf("Non-ACP resumed Turn 2: kind=%v resp=%q", d2.Kind, strings.TrimSpace(d2.Response))
		if d2.Kind != streamcli.TurnDone || !strings.Contains(d2.Response, "FALCON_9918") {
			t.Fatalf("Non-ACP continuity lost after resume: %+v", d2)
		}
	case <-time.After(60 * time.Second):
		t.Fatal("timeout waiting for Non-ACP resumed Turn 2")
	}
}
