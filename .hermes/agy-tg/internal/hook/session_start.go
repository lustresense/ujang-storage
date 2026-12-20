package hook

import (
	"encoding/json"
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
	"sort"
	"strings"
)

func buildBootstrapHeader(hermesDir string) string {
	skillsRoot := filepath.ToSlash(filepath.Join(hermesDir, "skills")) + "/"
	return fmt.Sprintf(
		"NATIVE UJANG PERSONA BOOTSTRAP (LIVE SYNC WITH ~/.hermes). "+
			"You are Ujang running natively on the agy agentloop harness with full Hermes workflow parity. "+
			"Follow SOUL.md, USER.md, and MEMORY.md faithfully "+
			"(delegate_task -> invoke_subagent/swarm/run_workflow, "+
			"skill_view -> read_file on %s, "+
			"memory/skill_manage -> autonomous edit_file on ~/.hermes/memories/ and ~/.hermes/skills/ without waiting for /learn, "+
			"session_search -> read-only query on ~/.hermes/state.db or ~/.hermes/agy-tg/runtime/sessions.sqlite).",
		skillsRoot,
	)
}

type sessionStartPayload struct {
	InjectSteps []injectStep `json:"injectSteps"`
}

type injectStep struct {
	SystemMessage systemMessage `json:"systemMessage"`
}

type systemMessage struct {
	SystemMessage string `json:"systemMessage"`
}

// BuildSessionStartJSON produces the exact JSON payload expected by AGY's
// SessionStart hook, replacing python3 ./scripts/load_hermes_ujang.py natively.
func BuildSessionStartJSON(hermesDir string) ([]byte, error) {
	sections := []string{buildBootstrapHeader(hermesDir)}

	files := [][2]string{
		{"SOUL.md", filepath.Join(hermesDir, "SOUL.md")},
		{"memories/USER.md", filepath.Join(hermesDir, "memories", "USER.md")},
		{"memories/MEMORY.md", filepath.Join(hermesDir, "memories", "MEMORY.md")},
	}
	for _, f := range files {
		data, err := os.ReadFile(f[1])
		if err == nil {
			sections = append(sections, "\n=== ~/.hermes/"+f[0]+" ===\n"+string(data))
		}
	}

	skills := listSkills(filepath.Join(hermesDir, "skills"))
	if len(skills) > 0 {
		sections = append(sections, "\n=== ~/.hermes/skills (INDEX) ===\n"+strings.Join(skills, ", "))
	}

	payload := sessionStartPayload{
		InjectSteps: []injectStep{
			{
				SystemMessage: systemMessage{
					SystemMessage: strings.Join(sections, "\n"),
				},
			},
		},
	}
	return json.Marshal(payload)
}

func listSkills(skillsDir string) []string {
	info, err := os.Stat(skillsDir)
	if err != nil || !info.IsDir() {
		return nil
	}
	var items []string
	_ = filepath.WalkDir(skillsDir, func(path string, d fs.DirEntry, err error) error {
		if err != nil {
			return nil
		}
		if d.IsDir() {
			name := d.Name()
			if path != skillsDir && strings.HasPrefix(name, ".") {
				return filepath.SkipDir
			}
			return nil
		}
		if d.Name() != "SKILL.md" {
			return nil
		}
		rel, err := filepath.Rel(skillsDir, filepath.Dir(path))
		if err != nil || rel == "." {
			return nil
		}
		for _, part := range strings.Split(filepath.ToSlash(rel), "/") {
			if strings.HasPrefix(part, ".") {
				return nil
			}
		}
		items = append(items, filepath.ToSlash(rel))
		return nil
	})
	sort.Strings(items)
	return items
}
