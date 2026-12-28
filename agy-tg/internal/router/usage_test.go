package router

import (
	"strings"
	"testing"
	"time"
)

func TestFormatUsageOutputStructured(t *testing.T) {
	sample := `{
		"status":"SUCCESS",
		"response":"Gemini Models\tWeekly Limit Remaining\t64%\t2026-12-12T22:36:40Z\n",
		"command":{
			"name":"usage",
			"data":{
				"groups":[
					{
						"name":"Gemini Models",
						"description":"Models within this group: Gemini 4 Neon, Gemini 4 Carbon",
						"buckets":[
							{"id":"gemini-weekly","name":"Weekly Limit Remaining","window":"weekly","remaining_fraction":0.6355,"reset_time":"2026-12-12T22:36:40Z"},
							{"id":"gemini-5h","name":"Five Hour Limit Remaining","window":"5h","remaining_fraction":0.4314,"reset_time":"2026-12-08T14:25:50Z"}
						]
					},
					{
						"name":"Claude and GPT models",
						"description":"Models within this group: Claude Opus 5.5, Claude Sonnet 5.5",
						"buckets":[
							{"id":"3p-weekly","name":"Weekly Limit Remaining","window":"weekly","remaining_fraction":0.3072,"reset_time":"2026-12-12T14:41:10Z"},
							{"id":"3p-5h","name":"Five Hour Limit Remaining","window":"5h","remaining_fraction":1,"reset_time":"1970-01-01T00:00:00Z"}
						]
					}
				]
			}
		}
	}`

	now := time.Date(2026, 12, 8, 11, 13, 0, 0, time.UTC) // 18:13 WIB
	got, err := FormatUsageOutput([]byte(sample), now)
	if err != nil {
		t.Fatalf("FormatUsageOutput error: %v", err)
	}
	for _, want := range []string{
		"AGY Quota",
		"sisa kuota tersedia",
		"**Gemini Models**",
		"**5-Jam:**",
		"43% sisa",
		"terpakai 57%",
		"3 jam 12 mnt lagi · 08 Des 21:25 WIB",
		"**Mingguan:**",
		"64% sisa",
		"terpakai 36%",
		"4 hari 11 jam lagi · 13 Des 05:36 WIB",
		"100% sisa",
		"Penuh (reset otomatis saat mulai dipakai)",
		"31% sisa",
	} {
		if !strings.Contains(got, want) {
			t.Fatalf("missing %q in formatted usage:\n%s", want, got)
		}
	}
	if strings.Contains(got, "1970-01-01") {
		t.Fatalf("epoch 1970 leaked in formatted usage:\n%s", got)
	}
	if strings.Index(got, "**5-Jam:**") > strings.Index(got, "**Mingguan:**") {
		t.Fatalf("expected 5-Jam before Mingguan:\n%s", got)
	}
}

func TestFormatUsageOutputFallbackPlainResponse(t *testing.T) {
	got, err := FormatUsageOutput([]byte(`{"response":"Quota: 90%"}`), time.Now())
	if err != nil || got != "Quota: 90%" {
		t.Fatalf("fallback mismatch: got=%q err=%v", got, err)
	}
}

func TestLiveUsageFooterAndFingerprint(t *testing.T) {
	now := time.Date(2026, 12, 12, 7, 25, 45, 0, time.UTC) // 14:25:45 WIB
	if got := FormatWIBClock(now); got != "14:25 WIB" {
		t.Fatalf("FormatWIBClock got %q", got)
	}
	if got := FormatWIBClockSec(now); got != "14:25:45 WIB" {
		t.Fatalf("FormatWIBClockSec got %q", got)
	}
	rawA := []byte(`{"command":{"name":"usage","data":{"groups":[{"name":"Gemini","buckets":[{"window":"5h","remaining_fraction":0.84,"reset_time":"2026-12-12T10:00:00Z"},{"window":"weekly","disabled":true,"remaining_fraction":1}]}]}}}`)
	rawB := []byte(`{"command":{"name":"usage","data":{"groups":[{"name":"Gemini","buckets":[{"window":"5h","remaining_fraction":0.83,"reset_time":"2026-12-12T10:00:00Z"},{"window":"weekly","disabled":true,"remaining_fraction":1}]}]}}}`)

	if UsageFingerprint(rawA) == UsageFingerprint(rawB) {
		t.Fatalf("expected fingerprint diff on quota drop")
	}
	txt, err := FormatLiveUsageOutput(rawA, now, "🟢 *Live · 14:25:45 WIB*")
	if err != nil {
		t.Fatalf("FormatLiveUsageOutput err: %v", err)
	}
	if !strings.Contains(txt, "*(persen = sisa kuota tersedia)*") ||
		!strings.Contains(txt, "*(nonaktif, menunggu reset)*") ||
		!strings.Contains(txt, "🟢 *Live · 14:25:45 WIB*") {
		t.Fatalf("unexpected live formatted output:\n%s", txt)
	}
}
