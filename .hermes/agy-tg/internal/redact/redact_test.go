package redact

import (
	"strings"
	"testing"
)

func TestRedactSensitive(t *testing.T) {
	raw := "curl -H 'Bearer secret123' -H \"Authorization: Bearer header456\" token=abc123 password:xyz sk-1234567890abcdef 12345678:AABBCCDDEEFFGGHHIIJJKKLL eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U ntn_1234567890abcdefgh secret_1234567890abcdef github_pat_1234567890abcdef AKIAIOSFODNN7EXAMPLE ya29.a0AfH6SMC123456789 https://myuser:mypass123@example.com/v1 https://api.telegram.org/bot123456789:AABBCCDDEEFFGGHHIIJJKKLLMMNN/sendMessage https://api.telegram.org/file/bot9876543:ZZYYXXWWVVUUTTSSRRQQPP/a.png ok"
	cleaned := RedactSensitive(raw)
	for _, leaked := range []string{
		"secret123", "header456", "abc123", "xyz", "sk-1234567890abcdef",
		"AABBCCDDEEFFGGHHIIJJKKLL", "ZZYYXXWWVVUUTTSSRRQQPP", "eyJhbGciOi", "ntn_1234567890abcdefgh",
		"secret_1234567890abcdef", "github_pat_1234567890abcdef",
		"AKIAIOSFODNN7EXAMPLE", "ya29.a0AfH6SMC123456789", "mypass123",
	} {
		if strings.Contains(cleaned, leaked) {
			t.Fatalf("secret leaked in %q: %s", cleaned, leaked)
		}
	}
	if !strings.Contains(cleaned, "[REDACTED]") ||
		!strings.Contains(cleaned, "https://[REDACTED]@example.com/v1") ||
		!strings.Contains(cleaned, "https://api.telegram.org/bot[REDACTED]/sendMessage") ||
		!strings.Contains(cleaned, "https://api.telegram.org/file/bot[REDACTED]/a.png") {
		t.Fatalf("expected [REDACTED] and scrubbed URLs in %q", cleaned)
	}

	longTail := "HEAD_ONLY_MARKER " + strings.Repeat("NOISE_", 40) + " FATAL_END Bearer sk-1234567890abcdef12"
	tail := CleanTailSingleLine(longTail, 160)
	if strings.Contains(tail, "HEAD_ONLY_MARKER") || strings.Contains(tail, "sk-1234567890") {
		t.Fatalf("CleanTailSingleLine kept head or secret: %q", tail)
	}
	if !strings.Contains(tail, "FATAL_END") || !strings.Contains(tail, "[REDACTED]") {
		t.Fatalf("CleanTailSingleLine missing tail or redaction: %q", tail)
	}
}
