package router

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"math"
	"os/exec"
	"strings"
	"time"

	"agy-tg/internal/redact"
)

const maxAgyCLIOutputBytes = 512 * 1024

type limitedBuffer struct {
	buf   bytes.Buffer
	limit int
}

func (b *limitedBuffer) Write(p []byte) (int, error) {
	n := len(p)
	if b.limit <= 0 {
		return n, nil
	}
	if rem := b.limit - b.buf.Len(); rem > 0 {
		if len(p) > rem {
			p = p[:rem]
		}
		_, _ = b.buf.Write(p)
	}
	return n, nil
}

func (b *limitedBuffer) Bytes() []byte  { return b.buf.Bytes() }
func (b *limitedBuffer) String() string { return b.buf.String() }

func runAgyBounded(ctx context.Context, agyBin, homeDir string, args ...string) ([]byte, []byte, error) {
	cmd := exec.CommandContext(ctx, agyBin, args...)
	if homeDir != "" {
		cmd.Dir = homeDir
	}
	configureUtilCmd(cmd)
	stdout := &limitedBuffer{limit: maxAgyCLIOutputBytes}
	stderr := &limitedBuffer{limit: maxAgyCLIOutputBytes}
	cmd.Stdout = stdout
	cmd.Stderr = stderr
	err := cmd.Run()
	return stdout.Bytes(), stderr.Bytes(), err
}

type usageJSONEnvelope struct {
	Response string `json:"response"`
	Command  *struct {
		Name string `json:"name"`
		Data *struct {
			Groups []usageGroup `json:"groups"`
		} `json:"data"`
	} `json:"command"`
}

type usageGroup struct {
	Name        string        `json:"name"`
	Description string        `json:"description"`
	Buckets     []usageBucket `json:"buckets"`
}

type usageBucket struct {
	ID                string  `json:"id"`
	Name              string  `json:"name"`
	Window            string  `json:"window"`
	Disabled          bool    `json:"disabled"`
	RemainingFraction float64 `json:"remaining_fraction"`
	ResetTime         string  `json:"reset_time"`
}

var idShortMonths = [...]string{
	"", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des",
}

func wibLocation() *time.Location {
	loc, err := time.LoadLocation("Asia/Jakarta")
	if err != nil {
		return time.FixedZone("WIB", 7*3600)
	}
	return loc
}

func usageBar(pct int, width int) string {
	if pct < 0 {
		pct = 0
	}
	if pct > 100 {
		pct = 100
	}
	filled := int(math.Round(float64(pct) * float64(width) / 100.0))
	if filled < 0 {
		filled = 0
	}
	if filled > width {
		filled = width
	}
	return strings.Repeat("█", filled) + strings.Repeat("░", width-filled)
}

func bucketWindowLabel(b usageBucket) string {
	switch strings.ToLower(strings.TrimSpace(b.Window)) {
	case "5h", "five_hour", "five-hour":
		return "5-Jam"
	case "weekly", "week":
		return "Mingguan"
	}
	low := strings.ToLower(b.Name)
	if strings.Contains(low, "five hour") || strings.Contains(low, "5-hour") || strings.Contains(low, "5h") {
		return "5-Jam"
	}
	if strings.Contains(low, "weekly") {
		return "Mingguan"
	}
	if strings.TrimSpace(b.Name) != "" {
		return strings.TrimSpace(b.Name)
	}
	return "Limit"
}

func formatResetCountdown(rawRFC3339 string, pct int, now time.Time) string {
	raw := strings.TrimSpace(rawRFC3339)
	if raw == "" {
		if pct >= 100 {
			return "Penuh (belum terpakai)"
		}
		return "Reset tidak diketahui"
	}
	t, err := time.Parse(time.RFC3339, raw)
	if err != nil {
		return "Reset: " + raw
	}
	// Epoch 1970-01-01 means bucket window has not started consuming yet.
	if t.Year() <= 1971 {
		if pct >= 100 {
			return "Penuh (reset otomatis saat mulai dipakai)"
		}
		return "Belum terjadwal"
	}
	wib := t.In(wibLocation())
	stamp := fmt.Sprintf("%02d %s %02d:%02d WIB", wib.Day(), idShortMonths[wib.Month()], wib.Hour(), wib.Minute())

	diff := t.Sub(now)
	if diff <= 0 {
		return fmt.Sprintf("Reset segera · %s", stamp)
	}
	totalMin := int(diff.Minutes())
	days := totalMin / (24 * 60)
	hours := (totalMin % (24 * 60)) / 60
	mins := totalMin % 60

	var rel string
	switch {
	case days > 0 && hours > 0:
		rel = fmt.Sprintf("%d hari %d jam", days, hours)
	case days > 0:
		rel = fmt.Sprintf("%d hari", days)
	case hours > 0 && mins > 0:
		rel = fmt.Sprintf("%d jam %d mnt", hours, mins)
	case hours > 0:
		rel = fmt.Sprintf("%d jam", hours)
	default:
		if mins < 1 {
			mins = 1
		}
		rel = fmt.Sprintf("%d mnt", mins)
	}
	return fmt.Sprintf("Reset %s lagi · %s", rel, stamp)
}

func cleanGroupSubtitle(desc string) string {
	d := strings.TrimSpace(desc)
	for _, prefix := range []string{"Models within this group:", "Models in this group:"} {
		if strings.HasPrefix(d, prefix) {
			d = strings.TrimSpace(strings.TrimPrefix(d, prefix))
			break
		}
	}
	return d
}

// FormatWIBClock formats a timestamp as "15:04 WIB" in Asia/Jakarta.
func FormatWIBClock(t time.Time) string {
	wib := t.In(wibLocation())
	return fmt.Sprintf("%02d:%02d WIB", wib.Hour(), wib.Minute())
}

// FormatWIBClockSec formats a timestamp as "15:04:05 WIB" in Asia/Jakarta.
func FormatWIBClockSec(t time.Time) string {
	wib := t.In(wibLocation())
	return fmt.Sprintf("%02d:%02d:%02d WIB", wib.Hour(), wib.Minute(), wib.Second())
}

func bucketRemainingPct(bk usageBucket) int {
	pct := int(math.Round(bk.RemainingFraction * 100.0))
	if pct < 0 {
		pct = 0
	}
	if pct > 100 {
		pct = 100
	}
	return pct
}

// UsageFingerprint returns a compact signature of quota buckets (or raw text fallback)
// so callers can detect real quota changes even before countdown text shifts.
func UsageFingerprint(outBytes []byte) string {
	var env usageJSONEnvelope
	if err := json.Unmarshal(outBytes, &env); err != nil {
		return string(bytes.TrimSpace(outBytes))
	}
	if env.Command != nil && env.Command.Data != nil && len(env.Command.Data.Groups) > 0 {
		var b strings.Builder
		for _, g := range env.Command.Data.Groups {
			b.WriteString(strings.TrimSpace(g.Name))
			b.WriteByte('|')
			for _, bk := range g.Buckets {
				fmt.Fprintf(&b, "%s:%v:%d:%s;", bucketWindowLabel(bk), bk.Disabled, bucketRemainingPct(bk), strings.TrimSpace(bk.ResetTime))
			}
		}
		return b.String()
	}
	return strings.TrimSpace(env.Response)
}

// FormatUsageOutput formats `agy -p /usage --output-format json` into a clean,
// Antigravity-CLI-inspired Telegram view with visual progress bars, clear
// remaining vs used percentages, and WIB reset countdowns.
func FormatUsageOutput(outBytes []byte, now time.Time) (string, error) {
	return FormatLiveUsageOutput(outBytes, now, "")
}

// FormatLiveUsageOutput formats `agy -p /usage --output-format json` with an optional
// status footer line (e.g. live indicator or paused timestamp).
func FormatLiveUsageOutput(outBytes []byte, now time.Time, footer string) (string, error) {
	var env usageJSONEnvelope
	if err := json.Unmarshal(outBytes, &env); err != nil {
		return "", fmt.Errorf("Output AGY /usage tidak valid.")
	}

	var body string
	if env.Command != nil && env.Command.Data != nil && len(env.Command.Data.Groups) > 0 {
		var b strings.Builder
		b.WriteString("📊 **AGY Quota** *(persen = sisa kuota tersedia)*\n")

		for _, g := range env.Command.Data.Groups {
			b.WriteString("\n**")
			b.WriteString(strings.TrimSpace(g.Name))
			b.WriteString("**\n")
			if sub := cleanGroupSubtitle(g.Description); sub != "" {
				fmt.Fprintf(&b, "*%s*\n", sub)
			}

			// Show 5-hour limit before weekly limit (most actionable first), preserving relative order otherwise.
			ordered := make([]usageBucket, 0, len(g.Buckets))
			for _, bk := range g.Buckets {
				if bucketWindowLabel(bk) == "5-Jam" {
					ordered = append(ordered, bk)
				}
			}
			for _, bk := range g.Buckets {
				if bucketWindowLabel(bk) != "5-Jam" {
					ordered = append(ordered, bk)
				}
			}

			for _, bk := range ordered {
				label := bucketWindowLabel(bk)
				if bk.Disabled {
					fmt.Fprintf(&b, "• **%s:** *(nonaktif, menunggu reset)*\n", label)
					continue
				}
				pct := bucketRemainingPct(bk)
				used := 100 - pct
				bar := usageBar(pct, 16)
				resetStr := formatResetCountdown(bk.ResetTime, pct, now)

				statusNote := fmt.Sprintf("terpakai %d%%", used)
				if pct >= 100 {
					statusNote = "penuh"
				} else if pct == 0 {
					statusNote = "habis"
				}

				fmt.Fprintf(&b, "• **%s:** `%s` **%d%% sisa** *(%s)*\n", label, bar, pct, statusNote)
				fmt.Fprintf(&b, "  ↻ %s\n", resetStr)
			}
		}
		body = strings.TrimSpace(b.String())
	} else if strings.TrimSpace(env.Response) != "" {
		body = strings.TrimSpace(env.Response)
	} else {
		var val map[string]any
		if err := json.Unmarshal(outBytes, &val); err == nil {
			if pretty, err := json.MarshalIndent(val, "", "  "); err == nil {
				body = string(pretty)
			}
		}
	}
	if body == "" {
		body = "OK"
	}
	if footer = strings.TrimSpace(footer); footer != "" {
		return body + "\n\n" + footer, nil
	}
	return body, nil
}

// FetchUsageRaw executes `agy -p /usage --output-format json` and returns the raw stdout JSON.
func FetchUsageRaw(ctx context.Context, agyBin, homeDir string) ([]byte, error) {
	tctx, cancel := context.WithTimeout(ctx, 30*time.Second)
	defer cancel()

	outBytes, errBytes, err := runAgyBounded(tctx, agyBin, homeDir, "-p", "/usage", "--output-format", "json")
	if err != nil {
		errTxt := strings.TrimSpace(string(errBytes))
		if errTxt == "" {
			errTxt = err.Error()
		}
		errTxt = redact.RedactSensitive(errTxt)
		runes := []rune(errTxt)
		if len(runes) > 160 {
			errTxt = string(runes[len(runes)-160:])
		}
		return nil, fmt.Errorf("AGY /usage gagal (%s).", errTxt)
	}
	return outBytes, nil
}

// RunUsage executes `agy -p /usage --output-format json` and formats the quota nicely.
func RunUsage(ctx context.Context, agyBin, homeDir string) (string, error) {
	outBytes, err := FetchUsageRaw(ctx, agyBin, homeDir)
	if err != nil {
		return "", err
	}
	return FormatUsageOutput(outBytes, time.Now())
}
