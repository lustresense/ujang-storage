//go:build windows

package streamcli

import (
	"bufio"
	"context"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// TestHelperStreamJSONAgy acts as a cross-machine mock `agy` process when invoked via agy.cmd.
func TestHelperStreamJSONAgy(t *testing.T) {
	if os.Getenv("AGY_WIN_HELPER_MODE") != "1" {
		return
	}
	scanner := bufio.NewScanner(os.Stdin)
	turn := 0
	for scanner.Scan() {
		line := strings.TrimSpace(scanner.Text())
		if line == "" {
			continue
		}
		turn++
		if turn == 1 {
			fmt.Println(`{"event":"init","conversation_id":"sid-win-cmd-1"}`)
			fmt.Println(`{"event":"step_update","step_update":{"step_index":0,"step_type":"tool","state":"ACTIVE","tool_info":{"name":"read_file","parameters":{"Path":"Membaca workspace Windows"}}}}`)
			fmt.Println(`{"event":"result","result":{"conversation_id":"sid-win-cmd-1","status":"COMPLETED","response":"Jawaban Windows CMD OK"}}`)
		} else {
			fmt.Println(`{"event":"step_update","step_update":{"step_index":1,"step_type":"tool","state":"ACTIVE","tool_info":{"name":"run_command","parameters":{"CommandLine":"Sedang kerja"}}}}`)
			time.Sleep(30 * time.Second)
		}
	}
	os.Exit(0)
}

// TestWindowsCmdStreamJSONAndKillTree verifies real Windows .cmd wrapper execution
// (with spaces in path), non-ACP stream-json round-trip, and process-tree cleanup on StopByUser.
func TestWindowsCmdStreamJSONAndKillTree(t *testing.T) {
	exe, err := os.Executable()
	if err != nil {
		t.Fatalf("os.Executable: %v", err)
	}
	tmp := t.TempDir()
	binDir := filepath.Join(tmp, "bin with spaces")
	workDir := filepath.Join(tmp, "work dir")
	if err := os.MkdirAll(binDir, 0o700); err != nil {
		t.Fatalf("mkdir binDir: %v", err)
	}
	if err := os.MkdirAll(workDir, 0o700); err != nil {
		t.Fatalf("mkdir workDir: %v", err)
	}

	cmdPath := filepath.Join(binDir, "agy.cmd")
	cmdScript := fmt.Sprintf("@echo off\r\nset AGY_WIN_HELPER_MODE=1\r\n%q -test.run TestHelperStreamJSONAgy\r\n", exe)
	if err := os.WriteFile(cmdPath, []byte(cmdScript), 0o600); err != nil {
		t.Fatalf("write agy.cmd: %v", err)
	}

	gotConv := ""
	sess, err := Start(cmdPath, workDir, "gpt-5.4", "", func(id string) {
		gotConv = id
	})
	if err != nil {
		t.Fatalf("Start(.cmd): %v", err)
	}
	defer sess.Kill()

	h1, queued, err := sess.SendPrompt("halo windows")
	if err != nil || queued {
		t.Fatalf("SendPrompt turn1: queued=%v err=%v", queued, err)
	}

	var sawProgress bool
	var doneEv TurnEvent
	deadline := time.After(10 * time.Second)
loop:
	for {
		select {
		case ev, ok := <-h1.Progress:
			if ok && strings.Contains(ev.Text, "Membaca workspace Windows") {
				sawProgress = true
			}
		case ev := <-h1.Done:
			doneEv = ev
			break loop
		case <-deadline:
			t.Fatalf("timeout waiting for turn1 via agy.cmd; errTail=%q", sess.ErrTail())
		}
	}
	if !sawProgress {
		t.Fatalf("expected progress event from Windows .cmd stream-json")
	}
	if doneEv.Kind != TurnDone || doneEv.Response != "Jawaban Windows CMD OK" || gotConv != "sid-win-cmd-1" {
		t.Fatalf("unexpected turn1 result: %+v gotConv=%q", doneEv, gotConv)
	}

	h2, queued, err := sess.SendPrompt("hang forever")
	if err != nil || queued {
		t.Fatalf("SendPrompt turn2: queued=%v err=%v", queued, err)
	}
	select {
	case <-h2.Progress:
	case <-time.After(10 * time.Second):
		t.Fatalf("timeout waiting for turn2 progress")
	}

	sess.StopByUser()
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	sess.WaitUntilDead(ctx)
	if sess.IsAlive() {
		t.Fatalf("expected session dead after StopByUser + WaitUntilDead")
	}

	select {
	case ev := <-h2.Done:
		if ev.Kind != TurnStopped {
			t.Fatalf("expected TurnStopped after StopByUser, got %+v", ev)
		}
	case <-time.After(5 * time.Second):
		t.Fatalf("timeout waiting for h2.Done after StopByUser")
	}
}
