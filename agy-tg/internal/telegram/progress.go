package telegram

import (
	"context"
	"fmt"
	"strings"
	"sync"
	"time"
)

// ProgressBubble implements single-bubble live tool + reasoning progress:
// throttled editMessageText (500ms), consecutive dedup (×N), auto-split >3500 chars,
// optional live Stop inline button, and periodic typing indicator (4.5s).
// HTTP send/edit operations are serialized with sendMu so rapid sub-millisecond
// events can never emit duplicate bubbles.
type ProgressBubble struct {
	sender       Sender
	chatID       string
	threadID     string
	editInterval time.Duration
	charLimit    int
	typingEvery  time.Duration

	mu               sync.Mutex
	sendMu           sync.Mutex
	msgID            int64
	lines            []string
	shown            string
	lastEdit         time.Time
	lastRaw          string
	repeatCount      int
	thinkingLineIdx  int
	showReasoning    bool
	stopCallbackData string
	flushTimer       *time.Timer
	typingCancel     context.CancelFunc
	closed           bool
}

// NewProgressBubble creates a progress bubble tracker for one active turn.
func NewProgressBubble(sender Sender, chatID, threadID string, editInterval time.Duration, charLimit int, typingEvery time.Duration) *ProgressBubble {
	if editInterval <= 0 {
		editInterval = 500 * time.Millisecond
	}
	if charLimit <= 0 {
		charLimit = 3500
	}
	if typingEvery <= 0 {
		typingEvery = 4500 * time.Millisecond
	}
	return &ProgressBubble{
		sender:          sender,
		chatID:          chatID,
		threadID:        threadID,
		editInterval:    editInterval,
		charLimit:       charLimit,
		typingEvery:     typingEvery,
		thinkingLineIdx: -1,
		showReasoning:   true,
	}
}

// SetShowReasoning controls whether thinking/narration lines render inside the bubble.
func (p *ProgressBubble) SetShowReasoning(show bool) {
	p.mu.Lock()
	p.showReasoning = show
	p.mu.Unlock()
}

// SetStopCallback sets an optional inline `[ 🛑 Stop ]` button shown while running.
func (p *ProgressBubble) SetStopCallback(callbackData string) {
	p.mu.Lock()
	p.stopCallbackData = strings.TrimSpace(callbackData)
	p.mu.Unlock()
}

// StartTyping begins the periodic typing indicator loop.
func (p *ProgressBubble) StartTyping(parent context.Context) {
	p.mu.Lock()
	if p.typingCancel != nil || p.closed {
		p.mu.Unlock()
		return
	}
	ctx, cancel := context.WithCancel(parent)
	p.typingCancel = cancel
	p.mu.Unlock()

	go func() {
		_ = p.sender.SendTyping(ctx, p.chatID, p.threadID)
		ticker := time.NewTicker(p.typingEvery)
		defer ticker.Stop()
		for {
			select {
			case <-ctx.Done():
				return
			case <-ticker.C:
				_ = p.sender.SendTyping(ctx, p.chatID, p.threadID)
			}
		}
	}()
}

// StopTyping halts the typing indicator loop.
func (p *ProgressBubble) StopTyping() {
	p.mu.Lock()
	cancel := p.typingCancel
	p.typingCancel = nil
	p.mu.Unlock()
	if cancel != nil {
		cancel()
	}
}

func truncateRunesSingleOrMulti(s string, maxRunes int) string {
	s = strings.TrimSpace(s)
	r := []rune(s)
	if len(r) <= maxRunes {
		return s
	}
	return strings.TrimSpace(string(r[:maxRunes-1])) + "…"
}

// AddThinking appends a finalized reasoning/thinking note when reasoning display is enabled.
func (p *ProgressBubble) AddThinking(ctx context.Context, text string) {
	text = truncateRunesSingleOrMulti(text, 320)
	if text == "" {
		return
	}
	p.mu.Lock()
	if p.closed || !p.showReasoning {
		p.mu.Unlock()
		return
	}
	p.thinkingLineIdx = -1
	p.mu.Unlock()
	p.AddLine(ctx, text)
}

// UpdateThinking updates the active in-place streaming reasoning line instead of appending dozens of lines.
func (p *ProgressBubble) UpdateThinking(ctx context.Context, text string) {
	text = truncateRunesSingleOrMulti(text, 320)
	if text == "" {
		return
	}

	p.sendMu.Lock()
	p.mu.Lock()
	if p.closed || !p.showReasoning {
		p.mu.Unlock()
		p.sendMu.Unlock()
		return
	}
	if p.thinkingLineIdx >= 0 && p.thinkingLineIdx < len(p.lines) {
		prevLen := len([]rune(p.lines[p.thinkingLineIdx]))
		nextLen := len([]rune(text))
		candidateTotal := 0
		for i, l := range p.lines {
			if i == p.thinkingLineIdx {
				candidateTotal += nextLen
			} else {
				candidateTotal += len([]rune(l))
			}
		}
		candidateTotal += len(p.lines)
		if candidateTotal <= p.charLimit || nextLen <= prevLen {
			p.lines[p.thinkingLineIdx] = text
			p.lastRaw = ""
			p.repeatCount = 0
			p.mu.Unlock()
			p.sendMu.Unlock()
			p.flush(ctx, false)
			return
		}
	}

	if wouldExceedLimit(p.lines, text, p.charLimit) {
		p.stopTimerLocked()
		body := strings.Join(p.lines, "\n")
		oldID := p.msgID
		stopData := p.stopCallbackData
		p.msgID = 0
		p.lines = []string{text}
		p.thinkingLineIdx = 0
		p.shown = ""
		p.lastRaw = ""
		p.repeatCount = 0
		p.mu.Unlock()

		p.deliverLive(ctx, oldID, body, activeStopMarkup(stopData))
		p.sendMu.Unlock()
		p.flush(ctx, false)
		return
	}

	p.lines = append(p.lines, text)
	p.thinkingLineIdx = len(p.lines) - 1
	p.lastRaw = ""
	p.repeatCount = 0
	p.mu.Unlock()
	p.sendMu.Unlock()

	p.flush(ctx, false)
}

// AddLine appends a tool progress line (deduplicating consecutive repeats as (×N))
// and schedules/executes a throttled Telegram edit.
func (p *ProgressBubble) AddLine(ctx context.Context, text string) {
	text = strings.TrimSpace(text)
	if text == "" {
		return
	}

	p.mu.Lock()
	if p.closed {
		p.mu.Unlock()
		return
	}
	p.thinkingLineIdx = -1
	if text == p.lastRaw && len(p.lines) > 0 {
		p.repeatCount++
		p.lines[len(p.lines)-1] = fmt.Sprintf("%s (×%d)", text, p.repeatCount+1)
		p.mu.Unlock()
		p.flush(ctx, false)
		return
	}

	if !wouldExceedLimit(p.lines, text, p.charLimit) {
		p.lastRaw = text
		p.repeatCount = 0
		p.lines = append(p.lines, text)
		p.mu.Unlock()
		p.flush(ctx, false)
		return
	}
	p.mu.Unlock()

	// Always acquire sendMu BEFORE mu (consistent lock order with flush/Finalize)
	// so a delayed flush timer cannot race and overwrite the overflowing bubble.
	p.sendMu.Lock()
	p.mu.Lock()
	if p.closed {
		p.mu.Unlock()
		p.sendMu.Unlock()
		return
	}
	if wouldExceedLimit(p.lines, text, p.charLimit) {
		p.stopTimerLocked()
		body := strings.Join(p.lines, "\n")
		oldID := p.msgID
		stopData := p.stopCallbackData
		p.msgID = 0
		p.lines = []string{text}
		p.thinkingLineIdx = -1
		p.shown = ""
		p.lastRaw = text
		p.repeatCount = 0
		p.mu.Unlock()

		p.deliverLive(ctx, oldID, body, activeStopMarkup(stopData))
		p.sendMu.Unlock()

		p.flush(ctx, false)
		return
	}
	p.lastRaw = text
	p.repeatCount = 0
	p.lines = append(p.lines, text)
	p.mu.Unlock()
	p.sendMu.Unlock()

	p.flush(ctx, false)
}

func wouldExceedLimit(lines []string, next string, limit int) bool {
	if len(lines) == 0 {
		return false
	}
	candidate := strings.Join(append(append([]string(nil), lines...), next), "\n")
	return len([]rune(candidate)) > limit
}

// Finalize stops typing/timers, flushes pending lines, and clears any active Stop button.
func (p *ProgressBubble) Finalize(ctx context.Context) {
	p.StopTyping()
	p.mu.Lock()
	p.closed = true
	p.stopTimerLocked()
	p.mu.Unlock()

	p.sendMu.Lock()
	defer p.sendMu.Unlock()

	p.mu.Lock()
	body := strings.Join(p.lines, "\n")
	stopCB := p.stopCallbackData
	hadStopMarkup := stopCB != "" && p.msgID != 0
	needFlush := len(p.lines) > 0 && (p.msgID == 0 || body != p.shown || hadStopMarkup)
	msgID := p.msgID
	p.mu.Unlock()

	if needFlush {
		var finalMarkup any
		if hadStopMarkup || (stopCB != "" && msgID > 0) {
			finalMarkup = emptyInlineMarkup()
		}
		if newID, ok := p.deliverSerialized(ctx, msgID, body, finalMarkup); ok {
			p.mu.Lock()
			p.shown = body
			if newID > 0 && p.msgID == 0 {
				p.msgID = newID
			}
			p.mu.Unlock()
		}
	}
}

func (p *ProgressBubble) stopTimerLocked() {
	if p.flushTimer != nil {
		p.flushTimer.Stop()
		p.flushTimer = nil
	}
}

func (p *ProgressBubble) flush(ctx context.Context, force bool) {
	p.sendMu.Lock()
	defer p.sendMu.Unlock()

	p.mu.Lock()
	if p.closed || len(p.lines) == 0 {
		p.mu.Unlock()
		return
	}
	body := strings.Join(p.lines, "\n")
	markup := activeStopMarkup(p.stopCallbackData)
	if p.msgID == 0 {
		p.mu.Unlock()
		if id, ok := p.deliverLive(ctx, 0, body, markup); ok {
			p.mu.Lock()
			p.shown = body
			p.lastEdit = time.Now()
			if id > 0 && p.msgID == 0 {
				p.msgID = id
			}
			p.mu.Unlock()
		}
		return
	}

	if body == p.shown && !force {
		p.mu.Unlock()
		return
	}

	remaining := p.editInterval - time.Since(p.lastEdit)
	if !force && remaining > 0 {
		if p.flushTimer == nil {
			p.flushTimer = time.AfterFunc(remaining, func() {
				p.mu.Lock()
				p.flushTimer = nil
				closed := p.closed
				p.mu.Unlock()
				if !closed {
					p.flush(ctx, true)
				}
			})
		}
		p.mu.Unlock()
		return
	}

	msgID := p.msgID
	p.mu.Unlock()

	if _, ok := p.deliverLive(ctx, msgID, body, markup); ok {
		p.mu.Lock()
		p.shown = body
		p.lastEdit = time.Now()
		p.mu.Unlock()
	}
}

func activeStopMarkup(callbackData string) any {
	if callbackData == "" {
		return nil
	}
	return InlineKeyboardMarkup{
		InlineKeyboard: [][]InlineKeyboardButton{
			{{Text: "🛑 Stop", CallbackData: callbackData}},
		},
	}
}

func emptyInlineMarkup() any {
	return InlineKeyboardMarkup{
		InlineKeyboard: [][]InlineKeyboardButton{},
	}
}

func (p *ProgressBubble) deliverLive(ctx context.Context, msgID int64, body string, replyMarkup any) (int64, bool) {
	liveCtx, cancel := context.WithTimeout(ctx, 5*time.Second)
	defer cancel()
	return p.deliverSerialized(liveCtx, msgID, body, replyMarkup)
}

func (p *ProgressBubble) deliverSerialized(ctx context.Context, msgID int64, body string, replyMarkup any) (int64, bool) {
	if strings.TrimSpace(body) == "" {
		return 0, false
	}
	if ms, ok := p.sender.(MarkupSender); ok && replyMarkup != nil {
		if msgID == 0 {
			id, err := ms.SendMessageWithMarkup(ctx, p.chatID, p.threadID, body, false, false, replyMarkup)
			return id, err == nil
		}
		err := ms.EditMessageWithMarkup(ctx, p.chatID, msgID, body, false, replyMarkup)
		return msgID, err == nil
	}
	if msgID == 0 {
		id, err := p.sender.SendMessage(ctx, p.chatID, p.threadID, body, false, false)
		return id, err == nil
	}
	err := p.sender.EditMessage(ctx, p.chatID, msgID, body, false)
	return msgID, err == nil
}
