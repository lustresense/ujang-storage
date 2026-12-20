package streamcli

import (
	"bytes"
	"encoding/json"
	"io"
	"os"
	"path/filepath"
	"runtime"
	"strings"

	"agy-tg/internal/redact"
)

func resolveDefaultHomeDir() string {
	if runtime.GOOS == "windows" {
		if v := strings.TrimSpace(os.Getenv("USERPROFILE")); v != "" {
			return v
		}
	}
	if v := strings.TrimSpace(os.Getenv("HOME")); v != "" {
		return v
	}
	h, _ := os.UserHomeDir()
	return strings.TrimSpace(h)
}

// lookupTranscriptThinking attempts a bounded read of AGY's local conversation
// transcript JSONL to recover reasoning text if stream-json only emitted token counts.
func lookupTranscriptThinking(convID string, stepIdx int) string {
	convID = strings.TrimSpace(convID)
	if convID == "" || stepIdx < 0 || strings.Contains(convID, "..") || strings.ContainsAny(convID, `/\`) {
		return ""
	}
	home := resolveDefaultHomeDir()
	if home == "" {
		return ""
	}

	candidates := []string{
		filepath.Join(home, ".gemini", "antigravity-cli", "brain", convID, ".system_generated", "logs", "transcript_full.jsonl"),
		filepath.Join(home, ".gemini", "antigravity-cli", "brain", convID, ".system_generated", "logs", "transcript.jsonl"),
	}
	for _, p := range candidates {
		f, err := os.Open(p)
		if err != nil {
			continue
		}
		info, statErr := f.Stat()
		if statErr != nil {
			_ = f.Close()
			continue
		}
		const tailLimit = 128 * 1024
		if info.Size() > tailLimit {
			_, _ = f.Seek(info.Size()-tailLimit, io.SeekStart)
		}
		raw, readErr := io.ReadAll(io.LimitReader(f, tailLimit+4096))
		_ = f.Close()
		if readErr != nil || len(raw) == 0 {
			continue
		}

		lines := bytes.Split(raw, []byte("\n"))
		for i := len(lines) - 1; i >= 0; i-- {
			line := bytes.TrimSpace(lines[i])
			if len(line) == 0 || line[0] != '{' {
				continue
			}
			var entry struct {
				StepIndex int    `json:"step_index"`
				Thinking  string `json:"thinking"`
			}
			if err := json.Unmarshal(line, &entry); err != nil {
				continue
			}
			if entry.StepIndex == stepIdx && strings.TrimSpace(entry.Thinking) != "" {
				return redact.RedactSensitive(strings.TrimSpace(entry.Thinking))
			}
		}
	}
	return ""
}
