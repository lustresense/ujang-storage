package state

import (
	"fmt"
	"os"
	"path/filepath"
	"testing"
)

func TestJSONStoreParityLifecycleAndExtensions(t *testing.T) {
	statePath := filepath.Join(t.TempDir(), "state.json")
	s, err := Open(statePath)
	if err != nil {
		t.Fatalf("Open: %v", err)
	}
	defer s.Close()

	// Enabled + DefaultStickyOn + Model + ProjectDir + Reasoning + TopicTitle
	if on, err := s.IsEnabled("u", "c", "1"); err != nil || on {
		t.Fatalf("default IsEnabled = (%v, %v), want false", on, err)
	}
	if on, err := s.IsEnabledDefault("u", "c", "1", true); err != nil || !on {
		t.Fatalf("IsEnabledDefault(true) = (%v, %v)", on, err)
	}
	if err := s.SetEnabled("u", "c", "1", true); err != nil {
		t.Fatal(err)
	}
	if on, err := s.IsEnabled("u", "c", "1"); err != nil || !on {
		t.Fatalf("SetEnabled failed: (%v, %v)", on, err)
	}

	m := "opus high"
	if err := s.SetModel("u", "c", "1", &m); err != nil {
		t.Fatal(err)
	}
	if got, _ := s.GetModel("u", "c", "1"); got != m {
		t.Fatalf("GetModel = %q, want %q", got, m)
	}
	if err := s.SetModel("u", "c", "1", nil); err != nil {
		t.Fatal(err)
	}
	if got, _ := s.GetModel("u", "c", "1"); got != "" {
		t.Fatalf("cleared model = %q, want empty", got)
	}

	if err := s.SetProjectDir("u", "c", "1", "/work/proj-a"); err != nil {
		t.Fatal(err)
	}
	if got, _ := s.GetProjectDir("u", "c", "1"); got != "/work/proj-a" {
		t.Fatalf("GetProjectDir = %q", got)
	}
	if err := s.SetTopicTitle("c", "1", "Project A"); err != nil {
		t.Fatal(err)
	}
	if got, _ := s.GetTopicTitle("c", "1"); got != "Project A" {
		t.Fatalf("GetTopicTitle = %q", got)
	}
	reasonOff := false
	if err := s.SetReasoning("u", "c", "1", &reasonOff); err != nil {
		t.Fatal(err)
	}
	if got, _ := s.IsReasoningDefault("u", "c", "1", true); got {
		t.Fatal("expected reasoning=false after explicit override")
	}

	// Claim deduplication
	ok1, err := s.ClaimMessage("c", "100")
	ok2, _ := s.ClaimMessage("c", "100")
	if err != nil || !ok1 || ok2 {
		t.Fatalf("ClaimMessage dedup failed: ok1=%v ok2=%v err=%v", ok1, ok2, err)
	}

	// Jobs & interrupted recovery
	if err := s.StartJob("c", "101"); err != nil {
		t.Fatal(err)
	}
	if err := s.StartJob("c", "102"); err != nil {
		t.Fatal(err)
	}
	if err := s.FinishJob("c", "101", "done"); err != nil {
		t.Fatal(err)
	}
	if n, err := s.MarkInterrupted(); err != nil || n != 1 {
		t.Fatalf("MarkInterrupted = (%d, %v), want 1", n, err)
	}
	if n, err := s.InterruptedCount(); err != nil || n != 1 {
		t.Fatalf("InterruptedCount = (%d, %v), want 1", n, err)
	}

	// Record, Sessions (newest first), Resume, ClearCurrent, KV
	if err := s.Record("u", "c", "1", "conv-1"); err != nil {
		t.Fatal(err)
	}
	if err := s.Record("u", "c", "1", "conv-2"); err != nil {
		t.Fatal(err)
	}
	list, _ := s.Sessions("u", "c", "1")
	if len(list) != 2 || list[0] != "conv-2" || list[1] != "conv-1" {
		t.Fatalf("Sessions order = %v, want [conv-2 conv-1]", list)
	}
	if err := s.Resume("u", "c", "1", "missing"); err != ErrNotFound {
		t.Fatalf("expected ErrNotFound, got %v", err)
	}
	if err := s.Resume("u", "c", "1", "conv-1"); err != nil {
		t.Fatal(err)
	}
	if cur, _ := s.Current("u", "c", "1"); cur != "conv-1" {
		t.Fatalf("Current = %q, want conv-1", cur)
	}
	if err := s.ClearCurrent("u", "c", "1"); err != nil {
		t.Fatal(err)
	}
	if cur, _ := s.Current("u", "c", "1"); cur != "" {
		t.Fatalf("after ClearCurrent = %q, want empty", cur)
	}
	if err := s.SetKV("offset", "42"); err != nil {
		t.Fatal(err)
	}

	// Re-open from disk to prove persistence + PruneOldRows
	for i := 0; i < 10; i++ {
		_ = s.StartJob("c", fmt.Sprintf("p%d", i))
		_ = s.FinishJob("c", fmt.Sprintf("p%d", i), "done")
	}
	pruned, err := s.PruneOldRows(4)
	if err != nil || pruned == 0 {
		t.Fatalf("PruneOldRows = (%d, %v), want >0", pruned, err)
	}

	s2, err := Open(statePath)
	if err != nil {
		t.Fatalf("reopen state.json: %v", err)
	}
	defer s2.Close()
	if v, _ := s2.GetKV("offset"); v != "42" {
		t.Fatalf("persisted KV = %q, want 42", v)
	}
	if got, _ := s2.GetProjectDir("u", "c", "1"); got != "/work/proj-a" {
		t.Fatalf("persisted ProjectDir = %q", got)
	}
	if _, err := os.Stat(statePath); err != nil {
		t.Fatalf("state.json missing: %v", err)
	}
}
