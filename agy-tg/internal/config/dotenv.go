package config

import (
	"bufio"
	"os"
	"path/filepath"
	"strings"
)

// loadDotEnvDefaults loads missing environment variables from standalone `.env`
// files (`AGY_TG_ENV_FILE`, `<exeDir>/.env`, or `<homeDir>/.agy-tg/.env`).
// Existing environment variables (even if explicitly set empty) are never overwritten.
func loadDotEnvDefaults() {
	for _, path := range dotEnvCandidatePaths() {
		if path == "" {
			continue
		}
		if loadDotEnvFile(path) {
			return
		}
	}
}

func dotEnvCandidatePaths() []string {
	var paths []string
	if explicit := strings.TrimSpace(os.Getenv("AGY_TG_ENV_FILE")); explicit != "" {
		paths = append(paths, explicit)
	}
	if exe, err := os.Executable(); err == nil && strings.TrimSpace(exe) != "" {
		paths = append(paths, filepath.Join(filepath.Dir(exe), ".env"))
	}
	home := resolveHomeDirRaw()
	if home != "" {
		paths = append(paths, filepath.Join(home, ".agy-tg", ".env"))
	}
	return paths
}

func resolveHomeDirRaw() string {
	if h := strings.TrimSpace(os.Getenv("HOME")); h != "" {
		return h
	}
	if h := strings.TrimSpace(os.Getenv("USERPROFILE")); h != "" {
		return h
	}
	if h, err := os.UserHomeDir(); err == nil && strings.TrimSpace(h) != "" {
		return strings.TrimSpace(h)
	}
	return ""
}

func loadDotEnvFile(path string) bool {
	f, err := os.Open(path)
	if err != nil {
		return false
	}
	defer f.Close()

	sc := bufio.NewScanner(f)
	firstLine := true
	for sc.Scan() {
		line := sc.Text()
		if firstLine {
			line = strings.TrimPrefix(line, "\ufeff")
			firstLine = false
		}
		line = strings.TrimSpace(line)
		if line == "" || strings.HasPrefix(line, "#") {
			continue
		}
		if strings.HasPrefix(line, "export ") {
			line = strings.TrimSpace(strings.TrimPrefix(line, "export "))
		}
		k, v, ok := strings.Cut(line, "=")
		if !ok {
			continue
		}
		key := strings.TrimSpace(k)
		if key == "" {
			continue
		}
		val := strings.TrimSpace(v)
		if len(val) >= 2 && ((val[0] == '"' && val[len(val)-1] == '"') || (val[0] == '\'' && val[len(val)-1] == '\'')) {
			val = val[1 : len(val)-1]
		}
		if _, exists := os.LookupEnv(key); !exists {
			_ = os.Setenv(key, val)
		}
	}
	return true
}
