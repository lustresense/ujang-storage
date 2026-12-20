package redact

import (
	"regexp"
	"strings"
)

var (
	reURLCreds       = regexp.MustCompile(`([a-zA-Z][a-zA-Z0-9+.-]*://)([^/\s:@]+):([^/\s@]+)@`)
	reTelegramBotURL = regexp.MustCompile(`/bot\d{6,}:[A-Za-z0-9_-]{20,}`)
)

func trimWrapQuotes(s string) string {
	return strings.Trim(s, `"'`+"`"+`,;)]`)
}

func looksLikeSecretToken(s string) bool {
	trimmed := trimWrapQuotes(s)
	prefixes := []string{
		"sk-", "ghp_", "gho_", "github_pat_",
		"ntn_", "secret_", "AKIA", "ya29.",
		"AIza", "xoxb-", "xoxp-",
	}
	for _, p := range prefixes {
		if strings.HasPrefix(trimmed, p) {
			return len(trimmed) >= 16
		}
	}
	if strings.HasPrefix(trimmed, "eyJ") && len(trimmed) >= 30 && strings.Count(trimmed, ".") == 2 {
		return isJWTLike(trimmed)
	}
	if left, right, ok := strings.Cut(trimmed, ":"); ok {
		if len(left) >= 6 && allASCIIDigits(left) && len(right) >= 20 && isTelegramTokenRight(right) {
			return true
		}
	}
	return false
}

func isJWTLike(s string) bool {
	for i := 0; i < len(s); i++ {
		c := s[i]
		if !((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '-' || c == '_' || c == '.' || c == '=') {
			return false
		}
	}
	return true
}

func allASCIIDigits(s string) bool {
	if s == "" {
		return false
	}
	for i := 0; i < len(s); i++ {
		if s[i] < '0' || s[i] > '9' {
			return false
		}
	}
	return true
}

func isTelegramTokenRight(s string) bool {
	for i := 0; i < len(s); i++ {
		c := s[i]
		if !((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_' || c == '-') {
			return false
		}
	}
	return true
}

func redactURLCreds(s string) string {
	return reTelegramBotURL.ReplaceAllString(reURLCreds.ReplaceAllString(s, "${1}[REDACTED]@"), "/bot[REDACTED]")
}

// RedactSensitive scrubs Bearer tokens (including quoted headers), JWTs,
// Notion/GitHub/AWS/Google/Slack/OpenAI API keys, Telegram bot tokens,
// URL basic-auth credentials, and key=value / key:value secret pairs.
func RedactSensitive(input string) string {
	parts := strings.Fields(input)
	if len(parts) == 0 {
		return ""
	}
	tokens := make([]string, 0, len(parts))
	for i := 0; i < len(parts); i++ {
		part := redactURLCreds(parts[i])
		unquoted := trimWrapQuotes(part)
		lower := strings.ToLower(unquoted)
		if lower == "bearer" && i+1 < len(parts) {
			tokens = append(tokens, part, "[REDACTED]")
			i++
			continue
		}
		if looksLikeSecretToken(part) {
			tokens = append(tokens, "[REDACTED]")
			continue
		}
		replaced := ""
		for _, sep := range []string{"=", ":"} {
			if k, v, ok := strings.Cut(part, sep); ok {
				kl := strings.ToLower(trimWrapQuotes(k))
				if strings.Contains(kl, "token") ||
					strings.Contains(kl, "secret") ||
					strings.Contains(kl, "password") ||
					strings.Contains(kl, "api_key") ||
					strings.Contains(kl, "apikey") ||
					strings.Contains(kl, "authorization") ||
					looksLikeSecretToken(v) {
					replaced = k + sep + "[REDACTED]"
					break
				}
			}
		}
		if replaced != "" {
			tokens = append(tokens, replaced)
		} else {
			tokens = append(tokens, part)
		}
	}
	return strings.Join(tokens, " ")
}

// CleanSingleLine collapses whitespace, scrubs secrets, and truncates to limit runes.
func CleanSingleLine(raw string, limit int) string {
	collapsed := strings.Join(strings.Fields(raw), " ")
	redacted := RedactSensitive(collapsed)
	runes := []rune(redacted)
	if len(runes) <= limit {
		return redacted
	}
	if limit <= 1 {
		return "…"
	}
	return string(runes[:limit-1]) + "…"
}

// CleanTailSingleLine collapses whitespace, keeps the last limit runes, and scrubs secrets.
func CleanTailSingleLine(raw string, limit int) string {
	collapsed := strings.Join(strings.Fields(raw), " ")
	if collapsed == "" {
		return ""
	}
	redacted := RedactSensitive(collapsed)
	runes := []rune(redacted)
	if len(runes) > limit && limit > 0 {
		return string(runes[len(runes)-limit:])
	}
	return redacted
}
