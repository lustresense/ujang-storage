package config

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestLoadFromEnvAndDefaults(t *testing.T) {
	t.Setenv("HOME", "/tmp/home-test")
	t.Setenv("HERMES_HOME", "/tmp/home-test/.hermes")
	t.Setenv("TELEGRAM_BOT_TOKEN", "123:TEST_TOK")
	t.Setenv("AGY_TG_ALLOWED_CHATS", "-1001,-1002")
	t.Setenv("AGY_TG_OWNER_ID", "999")
	t.Setenv("AGY_TG_FALLBACK_MODE", "pause")
	t.Setenv("AGY_TG_CRON_ENABLED", "false")
	t.Setenv("HERMES_CUSTOM_100_115_156_202_20128_API_KEY", "nr-key")

	cfg := Load()
	if cfg.TelegramToken != "123:TEST_TOK" {
		t.Fatalf("token = %q", cfg.TelegramToken)
	}
	if cfg.OwnerID != "999" {
		t.Fatalf("owner = %q", cfg.OwnerID)
	}
	if _, ok := cfg.AllowedChats["999"]; !ok {
		t.Fatal("owner ID should always be auto-added to AllowedChats")
	}
	if _, ok := cfg.AllowedChats["-1001"]; !ok {
		t.Fatal("custom chat -1001 missing")
	}
	if cfg.FallbackMode != "pause" || cfg.FallbackAPIKey != "nr-key" || cfg.CronEnabled {
		t.Fatalf("unexpected fallback/cron config: %+v", cfg)
	}

	// Invalid fallback mode defaults safely to ninerouter
	t.Setenv("AGY_TG_FALLBACK_MODE", "bogus")
	cfg2 := Load()
	if cfg2.FallbackMode != "ninerouter" {
		t.Fatalf("invalid fallback mode should default to ninerouter, got %q", cfg2.FallbackMode)
	}

	// Clean install defaults to agy-tg/runtime/state.json; falls back only if legacy state.json already exists without new state.json
	hermesTmp := filepath.Join(t.TempDir(), ".hermes")
	t.Setenv("HERMES_HOME", hermesTmp)
	t.Setenv("AGY_TG_RUNTIME_DIR", "")
	t.Setenv("AGY_TG_DB_PATH", "")
	t.Setenv("AGY_TG_STATE_PATH", "")
	cfgClean := Load()
	if !strings.HasSuffix(cfgClean.DBPath, filepath.Join("agy-tg", "runtime", "state.json")) {
		t.Fatalf("fresh DBPath = %q, want agy-tg/runtime/state.json", cfgClean.DBPath)
	}

	legacyDir := filepath.Join(hermesTmp, "agy-telegram-router", "runtime")
	_ = os.MkdirAll(legacyDir, 0o700)
	_ = os.WriteFile(filepath.Join(legacyDir, "state.json"), []byte(`{"version":1}`), 0o600)
	cfgLegacy := Load()
	if !strings.HasSuffix(cfgLegacy.DBPath, filepath.Join("agy-telegram-router", "runtime", "state.json")) {
		t.Fatalf("legacy continuity DBPath = %q", cfgLegacy.DBPath)
	}

	newDir := filepath.Join(hermesTmp, "agy-tg", "runtime")
	_ = os.MkdirAll(newDir, 0o700)
	_ = os.WriteFile(filepath.Join(newDir, "state.json"), []byte(`{"version":1}`), 0o600)
	cfgMigrated := Load()
	if !strings.HasSuffix(cfgMigrated.DBPath, filepath.Join("agy-tg", "runtime", "state.json")) {
		t.Fatalf("migrated DBPath = %q, want agy-tg/runtime/state.json", cfgMigrated.DBPath)
	}

	// Windows-style USERPROFILE fallback when HOME is unset
	t.Setenv("HOME", "")
	t.Setenv("USERPROFILE", "/tmp/win-userprofile")
	if gotHome := resolveHomeDir(); gotHome != "/tmp/win-userprofile" {
		t.Fatalf("resolveHomeDir USERPROFILE fallback = %q", gotHome)
	}

	// Standalone .env autoload via AGY_TG_ENV_FILE (including UTF-8 BOM) never overrides existing env vars
	envFile := filepath.Join(t.TempDir(), ".env")
	_ = os.WriteFile(envFile, []byte("\ufeff# comment\nexport TELEGRAM_BOT_TOKEN=\"777:FROM_DOTENV\"\nAGY_TG_FALLBACK_MODE='pause'\nAGY_TG_DEFAULT_ON=true\n"), 0o600)
	t.Setenv("AGY_TG_ENV_FILE", envFile)
	t.Setenv("TELEGRAM_BOT_TOKEN", "888:ALREADY_SET")
	_ = os.Unsetenv("AGY_TG_FALLBACK_MODE")
	_ = os.Unsetenv("AGY_TG_DEFAULT_ON")
	t.Cleanup(func() {
		_ = os.Unsetenv("AGY_TG_FALLBACK_MODE")
		_ = os.Unsetenv("AGY_TG_DEFAULT_ON")
	})
	cfgDot := Load()
	if cfgDot.TelegramToken != "888:ALREADY_SET" {
		t.Fatalf(".env should not override existing env var, got %q", cfgDot.TelegramToken)
	}
	if cfgDot.FallbackMode != "pause" || !cfgDot.DefaultStickyOn {
		t.Fatalf(".env failed to populate unset fields: %+v", cfgDot)
	}
}
