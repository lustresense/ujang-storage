package telegram

import (
	"fmt"
	"html"
	"regexp"
	"strings"
	"unicode"
	"unicode/utf8"
)

var (
	reFourFence  = regexp.MustCompile("(?s)````([A-Za-z0-9_+.-]*)\\n?(.*?)````")
	reFencedCode = regexp.MustCompile("(?s)```([A-Za-z0-9_+.-]*)\\n?(.*?)```")
	reInlineCode = regexp.MustCompile("`([^`\n]+)`")
	reLink       = regexp.MustCompile(`\[([^\]]+)\]\(((?:[^()\s]+|\([^()\s]*\))+)\)`)
	reBold       = regexp.MustCompile(`\*\*([^*\n]+)\*\*`)
	reStrike     = regexp.MustCompile(`~~([^~\n]+)~~`)
	reHeading    = regexp.MustCompile(`(?m)^#{1,6}\s+(.+)$`)
)

// MarkdownToHTML converts common Markdown responses into Telegram-safe HTML.
// - 4-backtick & 3-backtick fenced blocks are stashed first.
// - Links are processed before inline code to avoid nested <code><code>.
// - Bold/strike/italic are processed before headings to avoid nested <b><b>.
func MarkdownToHTML(md string) string {
	if md == "" {
		return ""
	}

	var placeholders []string
	stash := func(htmlFragment string) string {
		idx := len(placeholders)
		placeholders = append(placeholders, htmlFragment)
		return fmt.Sprintf("\x00PH%d\x00", idx)
	}

	stashFence := func(re *regexp.Regexp, s string) string {
		return re.ReplaceAllStringFunc(s, func(match string) string {
			sub := re.FindStringSubmatch(match)
			lang := strings.TrimSpace(sub[1])
			body := html.EscapeString(strings.TrimSuffix(sub[2], "\n"))
			if lang != "" {
				return stash(fmt.Sprintf(`<pre><code class="language-%s">%s</code></pre>`, html.EscapeString(lang), body))
			}
			return stash(fmt.Sprintf(`<pre>%s</pre>`, body))
		})
	}

	// 1. Stash 4-backtick then 3-backtick fenced code blocks so inner markdown is untouched.
	out := stashFence(reFourFence, md)
	out = stashFence(reFencedCode, out)

	// 2. Stash links BEFORE inline code to avoid nested <code><code>...</code></code>.
	out = reLink.ReplaceAllStringFunc(out, func(match string) string {
		sub := reLink.FindStringSubmatch(match)
		rawLabel := strings.TrimSpace(sub[1])
		url := strings.TrimSpace(sub[2])
		cleanLabel := html.EscapeString(strings.Trim(rawLabel, "`"))
		if strings.HasPrefix(url, "http://") || strings.HasPrefix(url, "https://") {
			return stash(fmt.Sprintf(`<a href="%s">%s</a>`, html.EscapeString(url), cleanLabel))
		}
		return stash("<code>" + cleanLabel + "</code>")
	})

	// 3. Stash remaining inline code spans.
	out = reInlineCode.ReplaceAllStringFunc(out, func(match string) string {
		sub := reInlineCode.FindStringSubmatch(match)
		return stash("<code>" + html.EscapeString(sub[1]) + "</code>")
	})

	// 4. Escape all remaining raw HTML characters.
	out = html.EscapeString(out)

	// 5. Inline formatting (**bold**, ~~strike~~, *italic*) BEFORE headings.
	out = reBold.ReplaceAllString(out, "<b>$1</b>")
	out = reStrike.ReplaceAllString(out, "<s>$1</s>")
	out = convertItalics(out)

	// 6. Headings -> bold lines without nested <b><b>.
	out = reHeading.ReplaceAllStringFunc(out, func(match string) string {
		sub := reHeading.FindStringSubmatch(match)
		inner := strings.ReplaceAll(strings.ReplaceAll(sub[1], "<b>", ""), "</b>", "")
		return "<b>" + inner + "</b>"
	})

	// 7. Blockquotes (`> text`).
	out = convertBlockquotes(out)

	// 8. Restore placeholders in reverse order.
	for i := len(placeholders) - 1; i >= 0; i-- {
		out = strings.ReplaceAll(out, fmt.Sprintf("\x00PH%d\x00", i), placeholders[i])
	}
	return out
}

func convertBlockquotes(s string) string {
	lines := strings.Split(s, "\n")
	var out []string
	var quoteBuf []string
	flushQuote := func() {
		if len(quoteBuf) == 0 {
			return
		}
		out = append(out, "<blockquote>"+strings.Join(quoteBuf, "\n")+"</blockquote>")
		quoteBuf = nil
	}
	for _, line := range lines {
		switch {
		case strings.HasPrefix(line, "&gt; "):
			quoteBuf = append(quoteBuf, strings.TrimPrefix(line, "&gt; "))
		case line == "&gt;":
			quoteBuf = append(quoteBuf, "")
		default:
			flushQuote()
			out = append(out, line)
		}
	}
	flushQuote()
	return strings.Join(out, "\n")
}

func isItalicOpenPrev(r rune, atStart bool) bool {
	if atStart {
		return true
	}
	return unicode.IsSpace(r) || strings.ContainsRune(`(["'>`, r)
}

func isItalicCloseNext(r rune, atEnd bool) bool {
	if atEnd {
		return true
	}
	return unicode.IsSpace(r) || strings.ContainsRune(`)]"',.!?:;<`, r)
}

func convertItalics(s string) string {
	lines := strings.Split(s, "\n")
	for li, line := range lines {
		if !strings.ContainsRune(line, '*') {
			continue
		}
		lines[li] = convertItalicsLine(line)
	}
	return strings.Join(lines, "\n")
}

func isGlobExtAfter(line string, starIdx int) bool {
	if starIdx+2 >= len(line) || line[starIdx+1] != '.' {
		return false
	}
	r, _ := utf8.DecodeRuneInString(line[starIdx+2:])
	return unicode.IsLetter(r) || unicode.IsDigit(r)
}

func convertItalicsLine(line string) string {
	type replacement struct {
		start int
		end   int
	}
	var reps []replacement
	openPos := -1

	for i := 0; i < len(line); i++ {
		if line[i] != '*' {
			continue
		}
		prevRune, atStart := rune(0), i == 0
		if !atStart {
			prevRune, _ = utf8.DecodeLastRuneInString(line[:i])
		}
		nextRune, atEnd := rune(0), i+1 >= len(line)
		if !atEnd {
			nextRune, _ = utf8.DecodeRuneInString(line[i+1:])
		}
		if prevRune == '*' || nextRune == '*' || prevRune == '/' || isGlobExtAfter(line, i) {
			continue
		}

		// Close match if we have a pending opener and boundaries are clean.
		if openPos >= 0 && i > openPos+1 && !atStart && !unicode.IsSpace(prevRune) && isItalicCloseNext(nextRune, atEnd) {
			reps = append(reps, replacement{start: openPos, end: i})
			openPos = -1
			continue
		}

		// Otherwise treat as a candidate opener only on clean word/punctuation boundaries.
		if !atEnd && !unicode.IsSpace(nextRune) && isItalicOpenPrev(prevRune, atStart) {
			openPos = i
		}
	}

	if len(reps) == 0 {
		return line
	}
	var b strings.Builder
	b.Grow(len(line) + len(reps)*5)
	pos := 0
	for _, rep := range reps {
		b.WriteString(line[pos:rep.start])
		b.WriteString("<i>")
		b.WriteString(line[rep.start+1 : rep.end])
		b.WriteString("</i>")
		pos = rep.end + 1
	}
	b.WriteString(line[pos:])
	return b.String()
}

// SplitText splits long Markdown messages under limit runes while preserving
// fenced code blocks (and indentation inside them) cleanly across chunk boundaries.
func SplitText(text string, limit int) []string {
	if limit <= 0 {
		limit = 3500
	}
	if len([]rune(text)) <= limit {
		return []string{text}
	}

	var chunks []string
	rem := text
	openFenceLang := ""
	inFence := false

	for {
		effLimit := limit
		if inFence {
			effLimit -= len([]rune("```" + openFenceLang + "\n\n```"))
			if effLimit < 200 && limit >= 400 {
				effLimit = limit / 2
			} else if effLimit < 1 {
				effLimit = 1
			}
		}
		if len([]rune(rem)) <= effLimit {
			break
		}

		runes := []rune(rem)
		windowLimit := limit
		if inFence {
			windowLimit -= len([]rune("```" + openFenceLang + "\n\n```"))
			if windowLimit < 200 && limit >= 400 {
				windowLimit = limit / 2
			} else if windowLimit < 1 {
				windowLimit = 1
			}
		} else if windowLimit > 20 && strings.Contains(string(runes[:minInt(windowLimit, len(runes))]), "```") {
			// Reserve 4 runes for closing "\n```" in case this chunk opens an unclosed fence.
			windowLimit -= 4
		}
		if windowLimit >= len(runes) {
			windowLimit = len(runes) - 1
		}
		if windowLimit <= 0 {
			windowLimit = len(runes)
		}

		window := string(runes[:windowLimit])
		cut := windowLimit
		if idx := strings.LastIndex(window, "\n\n"); idx >= 0 && len([]rune(window[:idx])) > windowLimit/3 {
			cut = len([]rune(window[:idx]))
		} else if idx := strings.LastIndex(window, "\n"); idx >= 0 && len([]rune(window[:idx])) > windowLimit/3 {
			cut = len([]rune(window[:idx]))
		} else if !inFence {
			if idx := strings.LastIndex(window, " "); idx >= 0 && len([]rune(window[:idx])) > windowLimit/2 {
				cut = len([]rune(window[:idx]))
			}
		}
		if cut <= 0 {
			cut = windowLimit
		}

		var piece string
		if inFence {
			piece = strings.TrimRight(strings.Trim(string(runes[:cut]), "\r\n"), " \t")
			if piece != "" {
				piece = "```" + openFenceLang + "\n" + piece
			}
		} else {
			piece = strings.TrimSpace(string(runes[:cut]))
		}
		nextInFence, nextLang := trackFenceState(piece, false, "")
		if nextInFence {
			piece += "\n```"
		}
		inFence = nextInFence
		openFenceLang = nextLang

		if piece != "" {
			chunks = append(chunks, piece)
		}
		if inFence {
			rem = strings.TrimLeft(string(runes[cut:]), "\r\n")
		} else {
			rem = strings.TrimLeft(string(runes[cut:]), " \r\n")
		}
	}

	var tail string
	if inFence {
		tail = strings.TrimRight(strings.Trim(rem, "\r\n"), " \t")
	} else {
		tail = strings.TrimSpace(rem)
	}
	if tail != "" {
		if inFence {
			tail = "```" + openFenceLang + "\n" + tail
			stillOpen, _ := trackFenceState(tail, false, "")
			if stillOpen {
				tail += "\n```"
			}
		}
		chunks = append(chunks, tail)
	}
	if len(chunks) == 0 {
		return []string{text}
	}
	return chunks
}

func minInt(a, b int) int {
	if a < b {
		return a
	}
	return b
}

func trackFenceState(s string, inFence bool, lang string) (bool, string) {
	for _, line := range strings.Split(s, "\n") {
		trimmed := strings.TrimSpace(line)
		if strings.HasPrefix(trimmed, "```") {
			if !inFence {
				inFence = true
				lang = strings.TrimSpace(strings.TrimPrefix(trimmed, "```"))
			} else {
				inFence = false
				lang = ""
			}
		}
	}
	return inFence, lang
}
