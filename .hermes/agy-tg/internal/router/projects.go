package router

import (
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"unicode"

	"agy-tg/internal/config"
	"agy-tg/internal/state"
	"agy-tg/internal/telegram"
)

// ProjectCandidate describes a discovered local project directory suitable as a thread workDir.
type ProjectCandidate struct {
	Name   string
	Path   string
	Marked bool
}

var projectMarkers = []string{".git", "go.mod", "package.json", "Cargo.toml", "pyproject.toml", "README.md"}

func expandUserPath(raw, homeDir string) string {
	s := strings.TrimSpace(raw)
	s = strings.Trim(s, `"'`)
	if s == "" || homeDir == "" {
		return s
	}
	if s == "~" {
		return homeDir
	}
	if strings.HasPrefix(s, "~/") || strings.HasPrefix(s, `~\`) {
		return filepath.Join(homeDir, filepath.FromSlash(s[2:]))
	}
	return s
}

func isExistingDir(path string) bool {
	if strings.TrimSpace(path) == "" {
		return false
	}
	info, err := os.Stat(path)
	return err == nil && info.IsDir()
}

// DetectProjectRoots returns existing workspace parent directories in priority order.
func DetectProjectRoots(cfg config.Config) []string {
	var raw []string
	if strings.TrimSpace(cfg.ProjectsDir) != "" {
		for _, item := range filepath.SplitList(cfg.ProjectsDir) {
			expanded := expandUserPath(item, cfg.HomeDir)
			if expanded != "" {
				raw = append(raw, expanded)
			}
		}
	}
	if cfg.HomeDir != "" {
		for _, sub := range []string{
			"projects",
			"Projects",
			"workspace",
			"workspaces",
			"dev",
			"code",
			"repos",
			filepath.Join("Documents", "Projects"),
			"Desktop",
		} {
			raw = append(raw, filepath.Join(cfg.HomeDir, sub))
		}
	}

	seen := make(map[string]struct{}, len(raw))
	var out []string
	for _, r := range raw {
		clean := filepath.Clean(r)
		if _, dup := seen[clean]; dup {
			continue
		}
		if isExistingDir(clean) {
			seen[clean] = struct{}{}
			out = append(out, clean)
		}
	}
	return out
}

func hasProjectMarker(dir string) bool {
	for _, m := range projectMarkers {
		if _, err := os.Stat(filepath.Join(dir, m)); err == nil {
			return true
		}
	}
	return false
}

// ListCandidateProjects scans immediate subdirectories of detected project roots.
func ListCandidateProjects(cfg config.Config, limit int) []ProjectCandidate {
	roots := DetectProjectRoots(cfg)
	seen := make(map[string]struct{})
	var out []ProjectCandidate

	for _, root := range roots {
		entries, err := os.ReadDir(root)
		if err != nil {
			continue
		}
		for _, entry := range entries {
			if !entry.IsDir() {
				continue
			}
			name := entry.Name()
			if strings.HasPrefix(name, ".") || strings.EqualFold(name, "node_modules") {
				continue
			}
			full := filepath.Join(root, name)
			if _, dup := seen[full]; dup {
				continue
			}
			seen[full] = struct{}{}
			out = append(out, ProjectCandidate{
				Name:   name,
				Path:   full,
				Marked: hasProjectMarker(full),
			})
		}
	}

	sort.Slice(out, func(i, j int) bool {
		if out[i].Marked != out[j].Marked {
			return out[i].Marked
		}
		li, lj := strings.ToLower(out[i].Name), strings.ToLower(out[j].Name)
		if li != lj {
			return li < lj
		}
		return out[i].Path < out[j].Path
	})

	if limit > 0 && len(out) > limit {
		out = out[:limit]
	}
	return out
}

func normalizeProjectSlug(s string) string {
	var b strings.Builder
	for _, r := range strings.ToLower(s) {
		if unicode.IsLetter(r) || unicode.IsDigit(r) {
			b.WriteRune(r)
		}
	}
	return b.String()
}

// ResolveProjectSelection validates an explicit directory path or candidate project name.
func ResolveProjectSelection(cfg config.Config, rawArg string) (string, error) {
	trimmed := strings.TrimSpace(rawArg)
	if trimmed == "" {
		return "", fmt.Errorf("path folder kosong")
	}
	expanded := expandUserPath(trimmed, cfg.HomeDir)
	if isExistingDir(expanded) {
		abs, err := filepath.Abs(expanded)
		if err == nil {
			return abs, nil
		}
		return filepath.Clean(expanded), nil
	}

	wantSlug := normalizeProjectSlug(trimmed)
	for _, c := range ListCandidateProjects(cfg, 128) {
		if strings.EqualFold(c.Name, trimmed) || (wantSlug != "" && normalizeProjectSlug(c.Name) == wantSlug) {
			return c.Path, nil
		}
	}
	return "", fmt.Errorf("folder tidak ditemukan: %s", expanded)
}

// ResolveTopicWorkDir resolves the project label and working directory for a chat/topic.
// Priority: explicit stored ProjectDir -> topic title auto-match -> homeDir fallback.
func ResolveTopicWorkDir(store *state.Store, cfg config.Config, user, chat, thread string, msg *telegram.Message, fallbackLabel string) (string, string) {
	if msg != nil && store != nil {
		if title := strings.TrimSpace(msg.TopicTitle()); title != "" {
			_ = store.SetTopicTitle(chat, thread, title)
		}
	}

	var storedTitle string
	if store != nil {
		if saved, err := store.GetProjectDir(user, chat, thread); err == nil && saved != "" {
			if isExistingDir(saved) {
				return filepath.Base(saved), saved
			}
		}
		storedTitle, _ = store.GetTopicTitle(chat, thread)
	}

	if storedTitle != "" {
		if want := normalizeProjectSlug(storedTitle); want != "" {
			var matches []ProjectCandidate
			for _, c := range ListCandidateProjects(cfg, 128) {
				if normalizeProjectSlug(c.Name) == want {
					matches = append(matches, c)
				}
			}
			if len(matches) == 1 {
				if store != nil {
					_ = store.SetProjectDir(user, chat, thread, matches[0].Path)
				}
				return matches[0].Name, matches[0].Path
			}
		}
		fallbackLabel = storedTitle
	}

	if cfg.HomeDir != "" {
		return fallbackLabel, cfg.HomeDir
	}
	return fallbackLabel, "."
}
