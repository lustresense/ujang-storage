package hook

import (
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestBuildSessionStartJSONParity(t *testing.T) {
	root := t.TempDir()
	_ = os.MkdirAll(filepath.Join(root, "memories"), 0o700)
	_ = os.MkdirAll(filepath.Join(root, "skills", "devops", "remote-access-safety"), 0o700)
	_ = os.MkdirAll(filepath.Join(root, "skills", ".archive", "old-skill"), 0o700)
	_ = os.MkdirAll(filepath.Join(root, "skills", "parsing-optimize"), 0o700)

	_ = os.WriteFile(filepath.Join(root, "SOUL.md"), []byte("SOUL_BODY"), 0o600)
	_ = os.WriteFile(filepath.Join(root, "memories", "USER.md"), []byte("USER_BODY"), 0o600)
	_ = os.WriteFile(filepath.Join(root, "memories", "MEMORY.md"), []byte("MEMORY_BODY"), 0o600)
	_ = os.WriteFile(filepath.Join(root, "skills", "devops", "remote-access-safety", "SKILL.md"), []byte("# s"), 0o600)
	_ = os.WriteFile(filepath.Join(root, "skills", ".archive", "old-skill", "SKILL.md"), []byte("# hidden"), 0o600)
	_ = os.WriteFile(filepath.Join(root, "skills", "parsing-optimize", "SKILL.md"), []byte("# p"), 0o600)

	raw, err := BuildSessionStartJSON(root)
	if err != nil {
		t.Fatalf("BuildSessionStartJSON: %v", err)
	}

	var parsed struct {
		InjectSteps []struct {
			SystemMessage struct {
				SystemMessage string `json:"systemMessage"`
			} `json:"systemMessage"`
		} `json:"injectSteps"`
	}
	if err := json.Unmarshal(raw, &parsed); err != nil {
		t.Fatalf("invalid JSON: %v", err)
	}
	if len(parsed.InjectSteps) != 1 {
		t.Fatalf("expected 1 injectStep, got %d", len(parsed.InjectSteps))
	}
	msg := parsed.InjectSteps[0].SystemMessage.SystemMessage
	for _, want := range []string{
		"NATIVE UJANG PERSONA BOOTSTRAP",
		"SOUL_BODY",
		"USER_BODY",
		"MEMORY_BODY",
		"devops/remote-access-safety, parsing-optimize",
	} {
		if !strings.Contains(msg, want) {
			t.Fatalf("missing %q in systemMessage", want)
		}
	}
	if strings.Contains(msg, "old-skill") {
		t.Fatal("hidden .archive skill should be skipped")
	}
}
