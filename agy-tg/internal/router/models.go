package router

import (
	"context"
	"errors"
	"strings"
	"time"
)

// ValidModelName validates raw AGY model IDs (`^[A-Za-z0-9][A-Za-z0-9._:-]{1,99}$`).
func ValidModelName(model string) bool {
	if len(model) < 2 || len(model) > 100 {
		return false
	}
	for i := 0; i < len(model); i++ {
		c := model[i]
		isAlphaNum := (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9')
		if i == 0 {
			if !isAlphaNum {
				return false
			}
			continue
		}
		if !isAlphaNum && c != '.' && c != '_' && c != ':' && c != '-' {
			return false
		}
	}
	return true
}

// ResolveModelAlias resolves human-friendly aliases across all AGY CLI models
// (Neon, Carbon, Hydrogen/Hidrogen, Orchestrator, Claude Opus 5.5, Claude Sonnet 5.5,
// plus raw model IDs and "default"). Returns (nil, nil) when resetting to default.
func ResolveModelAlias(input string) (*string, error) {
	resolved, _, err := resolveModelWithMeta(input)
	return resolved, err
}

// ResolveModelWithMeta resolves human-friendly aliases and also reports whether the input
// matched a built-in alias (true) vs a raw model ID (false).
func ResolveModelWithMeta(input string) (*string, bool, error) {
	return resolveModelWithMeta(input)
}

func resolveModelWithMeta(input string) (*string, bool, error) {
	trimmed := strings.TrimSpace(input)
	if trimmed == "" {
		return nil, false, errors.New("Nama model kosong.")
	}
	repl := strings.NewReplacer("-", " ", "_", " ", ".", " ")
	norm := strings.Join(strings.Fields(strings.ToLower(repl.Replace(trimmed))), " ")

	set := func(m string) (*string, bool, error) { return &m, true, nil }

	switch norm {
	case "default", "reset", "off", "auto":
		return nil, true, nil

	// Gemini 4 Hydrogen
	case "low", "hydrogen low", "hidrogen low", "gemini 4 hydrogen low", "g4 low":
		return set("gemini-4-hydrogen-low")
	case "medium", "med", "hydrogen medium", "hydrogen med", "hidrogen medium", "hidrogen med", "gemini 4 hydrogen medium", "g4 medium", "g4 med":
		return set("gemini-4-hydrogen-medium")
	case "high", "hydrogen", "hidrogen", "hydrogen high", "hidrogen high", "gemini 4 hydrogen high", "g4 high":
		return set("gemini-4-hydrogen-high")
	case "xhigh", "x high", "extra high", "hydrogen xhigh", "hidrogen xhigh", "hydrogen x high", "hidrogen x high", "gemini 4 hydrogen xhigh", "g4 xhigh":
		return set("gemini-4-hydrogen-xhigh")

	// Gemini 4 Neon
	case "neon low", "gemini 4 neon low", "g4 neon low":
		return set("gemini-4-neon-low")
	case "neon medium", "neon med", "gemini 4 neon medium", "g4 neon med":
		return set("gemini-4-neon-medium")
	case "neon", "neon high", "gemini 4 neon high", "g4 neon high":
		return set("gemini-4-neon-high")
	case "neon xhigh", "neon x high", "gemini 4 neon xhigh", "g4 neon xhigh":
		return set("gemini-4-neon-xhigh")

	// Gemini 4 Carbon
	case "carbon low", "karbon low", "gemini 4 carbon low":
		return set("gemini-4-carbon-low")
	case "carbon medium", "carbon med", "karbon medium", "karbon med", "gemini 4 carbon medium":
		return set("gemini-4-carbon-medium")
	case "carbon", "karbon", "carbon high", "karbon high", "gemini 4 carbon high":
		return set("gemini-4-carbon-high")

	// Orchestrator
	case "orchestrator", "orchestrator carbon", "pro orchestrator":
		return set("gemini-pro-orchestrator")
	case "orchestrator neon", "pro orchestrator neon":
		return set("gemini-pro-orchestrator-neon")
	case "orchestrator argon", "pro orchestrator argon":
		return set("gemini-pro-orchestrator-argon")

	// Claude Opus 5.5
	case "opus low", "claude opus low", "opus 5 5 low", "claude opus 5 5 low":
		return set("claude-opus-5-5-low")
	case "opus medium", "opus med", "claude opus medium", "claude opus med", "opus 5 5 medium", "claude opus 5 5 medium":
		return set("claude-opus-5-5-medium")
	case "opus", "claude opus", "opus high", "claude opus high", "opus 5 5 high", "claude opus 5 5 high":
		return set("claude-opus-5-5-high")

	// Claude Sonnet 5.5
	case "sonnet low", "claude sonnet low", "sonnet 5 5 low", "claude sonnet 5 5 low":
		return set("claude-sonnet-5-5-low")
	case "sonnet medium", "sonnet med", "claude sonnet medium", "claude sonnet med", "sonnet 5 5 medium", "claude sonnet 5 5 medium":
		return set("claude-sonnet-5-5-medium")
	case "sonnet", "claude sonnet", "sonnet high", "claude sonnet high", "sonnet 5 5 high", "claude sonnet 5 5 high":
		return set("claude-sonnet-5-5-high")
	}

	if ValidModelName(trimmed) {
		return &trimmed, false, nil
	}
	return nil, false, errors.New("Nama/alias model tidak valid. Contoh: neon high, hydrogen high, carbon high, opus high, sonnet high, default, atau /agy model list.")
}

// ValidateRawModelAgainstCLI checks a non-alias model ID against live `agy models`
// when available. If `agy models` fails or returns no parseable IDs, it allows the
// regex-validated ID so offline/mocked tests remain resilient.
func ValidateRawModelAgainstCLI(ctx context.Context, agyBin, homeDir, modelID string) error {
	tctx, cancel := context.WithTimeout(ctx, 4*time.Second)
	defer cancel()
	out, _, err := runAgyBounded(tctx, agyBin, homeDir, "models")
	if err != nil {
		return nil
	}
	var ids []string
	for _, raw := range strings.Split(string(out), "\n") {
		fields := strings.Fields(strings.TrimSpace(raw))
		if len(fields) > 0 && ValidModelName(fields[0]) && !strings.EqualFold(fields[0], "Fetching") {
			ids = append(ids, fields[0])
		}
	}
	if len(ids) == 0 {
		return nil
	}
	for _, id := range ids {
		if id == modelID {
			return nil
		}
	}
	return errors.New("Model \"" + modelID + "\" tidak ditemukan di /agy model list.")
}

// ListModels runs `agy models` and returns the cleaned available model list.
func ListModels(ctx context.Context, agyBin, homeDir string) (string, error) {
	tctx, cancel := context.WithTimeout(ctx, 20*time.Second)
	defer cancel()
	out, _, err := runAgyBounded(tctx, agyBin, homeDir, "models")
	if err != nil {
		return "", errors.New("Gagal mengambil daftar model AGY.")
	}
	var lines []string
	for _, raw := range strings.Split(string(out), "\n") {
		line := strings.TrimSpace(raw)
		if line == "" || strings.Contains(line, "Fetching available models") {
			continue
		}
		lines = append(lines, line)
	}
	if len(lines) == 0 {
		return "Daftar model kosong.", nil
	}
	return "Model AGY tersedia:\n" + strings.Join(lines, "\n"), nil
}
