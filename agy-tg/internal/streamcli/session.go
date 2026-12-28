package streamcli

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os/exec"
	"sort"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"agy-tg/internal/redact"
)

const (
	maxStreamLineBytes = 8 * 1024 * 1024 // 8 MiB max NDJSON line
	maxStderrBytes     = 64 * 1024       // 64 KiB bounded stderr tail
)

// TurnEventKind identifies terminal and streaming events for a single turn.
type TurnEventKind int

const (
	TurnProgress TurnEventKind = iota
	TurnDelta
	TurnThinking
	TurnDone
	TurnStopped
	TurnError
)

// TurnEvent is delivered on TurnHandle channels.
type TurnEvent struct {
	Kind           TurnEventKind
	Text           string
	IsDelta        bool
	Response       string
	ConversationID string
	Err            string
}

// TurnHandle gives callers dedicated progress and terminal channels for one turn.
type TurnHandle struct {
	Progress <-chan TurnEvent
	Done     <-chan TurnEvent
}

type pendingStepNote struct {
	text       string
	thinkToks  int
	durSec     float64
	flushedOut bool
}

type turnState struct {
	progress        chan TurnEvent
	done            chan TurnEvent
	accumText       strings.Builder
	seenSteps       map[int]string
	stepText        map[int]*strings.Builder
	stepNotes       map[int]*pendingStepNote
	thinkBuf        strings.Builder
	activeThinkStep int
	closed          bool
}

// Session manages a persistent, warm, non-ACP `agy --input-format stream-json
// --output-format stream-json` child process for a single Telegram topic.
type Session struct {
	PID int

	cmd   *exec.Cmd
	stdin io.WriteCloser

	writeMu sync.Mutex

	mu            sync.Mutex
	convID        string
	model         string
	workDir       string
	resumeID      string
	alive         bool
	stoppedByUser bool
	lastUsed      time.Time
	active        *turnState
	queue         []*turnState
	onConvID      func(string)

	stderrMu  sync.Mutex
	stderrBuf []byte

	killed atomic.Bool
	doneCh chan struct{}
}

// Start spawns a persistent non-ACP `agy` stream-json process.
// Note: `agy --input-format stream-json` emits its `init` event after receiving
// the first user message, so Start returns immediately once the child is spawned.
func Start(agyBinary, workDir, model, resumeID string, onConvID func(string)) (*Session, error) {
	args := Args(model, resumeID)
	cmd := exec.Command(agyBinary, args...)
	if workDir != "" {
		cmd.Dir = workDir
	}
	configureCmdProc(cmd)
	cmd.WaitDelay = 3 * time.Second

	stdin, err := cmd.StdinPipe()
	if err != nil {
		return nil, fmt.Errorf("streamcli stdin pipe: %w", err)
	}
	stdout, err := cmd.StdoutPipe()
	if err != nil {
		_ = stdin.Close()
		return nil, fmt.Errorf("streamcli stdout pipe: %w", err)
	}
	stderr, err := cmd.StderrPipe()
	if err != nil {
		_ = stdin.Close()
		return nil, fmt.Errorf("streamcli stderr pipe: %w", err)
	}

	if err := cmd.Start(); err != nil {
		_ = stdin.Close()
		return nil, fmt.Errorf("start agy stream-json: %w", err)
	}

	s := &Session{
		PID:      cmd.Process.Pid,
		cmd:      cmd,
		stdin:    stdin,
		convID:   strings.TrimSpace(resumeID),
		model:    strings.TrimSpace(model),
		workDir:  workDir,
		resumeID: strings.TrimSpace(resumeID),
		alive:    true,
		lastUsed: time.Now(),
		onConvID: onConvID,
		doneCh:   make(chan struct{}),
	}

	go s.readStderr(stderr)
	go s.readStdoutAndWait(stdout)
	return s, nil
}

// ID returns the currently known AGY conversation UUID (may be updated once `init` arrives).
func (s *Session) ID() string {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.convID
}

// Model returns the model flag this process was spawned with.
func (s *Session) Model() string {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.model
}

// WorkDir returns the working directory this process was spawned in.
func (s *Session) WorkDir() string {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.workDir
}

// IsAlive reports whether the child process is still running.
func (s *Session) IsAlive() bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.alive
}

// HasActiveTurn reports whether any turn is currently running or queued.
func (s *Session) HasActiveTurn() bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.active != nil || len(s.queue) > 0
}

// IdleDuration returns time elapsed since the last activity on this session.
func (s *Session) IdleDuration() time.Duration {
	s.mu.Lock()
	defer s.mu.Unlock()
	return time.Since(s.lastUsed)
}

// TouchActivity refreshes the session's last-activity timestamp.
func (s *Session) TouchActivity() {
	s.mu.Lock()
	s.lastUsed = time.Now()
	s.mu.Unlock()
}

// ErrTail returns a redacted short tail (last 180 runes) of stderr for diagnostics.
func (s *Session) ErrTail() string {
	s.stderrMu.Lock()
	raw := string(s.stderrBuf)
	s.stderrMu.Unlock()
	return redact.CleanTailSingleLine(raw, 180)
}

// DoneCh returns a channel closed once the child process exits and all readers drain.
func (s *Session) DoneCh() <-chan struct{} {
	return s.doneCh
}

type streamInputMessage struct {
	Event   string                 `json:"event"`
	Message streamInputUserMessage `json:"message"`
}

type streamInputUserMessage struct {
	Content string `json:"content"`
}

// SendPrompt writes a user NDJSON event to the persistent `agy` stdin.
// If another turn is already running, the new turn automatically queues in FIFO order
// (matching native `--input-format stream-json` behavior) and `queued` is returned as true.
func (s *Session) SendPrompt(prompt string) (handle TurnHandle, queued bool, err error) {
	payload, err := json.Marshal(streamInputMessage{
		Event: "user",
		Message: streamInputUserMessage{
			Content: prompt,
		},
	})
	if err != nil {
		return TurnHandle{}, false, fmt.Errorf("marshal prompt: %w", err)
	}
	payload = append(payload, '\n')

	ts := &turnState{
		progress:        make(chan TurnEvent, 64),
		done:            make(chan TurnEvent, 1),
		seenSteps:       make(map[int]string),
		stepText:        make(map[int]*strings.Builder),
		stepNotes:       make(map[int]*pendingStepNote),
		activeThinkStep: -1,
	}

	s.writeMu.Lock()
	defer s.writeMu.Unlock()

	s.mu.Lock()
	if !s.alive {
		s.mu.Unlock()
		return TurnHandle{}, false, errors.New("stream AGY sudah berhenti")
	}
	wasBusy := s.active != nil
	if s.active == nil {
		s.active = ts
	} else {
		s.queue = append(s.queue, ts)
	}
	s.lastUsed = time.Now()
	s.mu.Unlock()

	if _, werr := s.stdin.Write(payload); werr != nil {
		s.removeTurnOnWriteErr(ts)
		return TurnHandle{}, false, fmt.Errorf("tulis prompt ke AGY gagal: %w", werr)
	}

	return TurnHandle{
		Progress: ts.progress,
		Done:     ts.done,
	}, wasBusy, nil
}

func (s *Session) removeTurnOnWriteErr(target *turnState) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.active == target {
		if len(s.queue) > 0 {
			s.active = s.queue[0]
			s.queue = s.queue[1:]
		} else {
			s.active = nil
		}
	} else {
		for i, q := range s.queue {
			if q == target {
				s.queue = append(s.queue[:i], s.queue[i+1:]...)
				break
			}
		}
	}
	if !target.closed {
		target.closed = true
		close(target.progress)
		close(target.done)
	}
}

// StopByUser terminates the child process group cleanly due to `/agy stop`.
func (s *Session) StopByUser() {
	s.mu.Lock()
	s.stoppedByUser = true
	s.mu.Unlock()
	s.Kill()
}

// Kill forcefully kills the entire process group / tree of the `agy` child process.
func (s *Session) Kill() {
	if !s.killed.CompareAndSwap(false, true) {
		return
	}
	_ = s.stdin.Close()
	killProcessTree(s.cmd, s.PID)
}

// WaitUntilDead waits up to timeout for the process to exit after Kill.
func (s *Session) WaitUntilDead(ctx context.Context) {
	select {
	case <-s.doneCh:
	case <-ctx.Done():
	}
}

func (s *Session) readStderr(r io.Reader) {
	buf := make([]byte, 4096)
	for {
		n, err := r.Read(buf)
		if n > 0 {
			s.stderrMu.Lock()
			s.stderrBuf = append(s.stderrBuf, buf[:n]...)
			if len(s.stderrBuf) > maxStderrBytes {
				s.stderrBuf = append([]byte(nil), s.stderrBuf[len(s.stderrBuf)-maxStderrBytes:]...)
			}
			s.stderrMu.Unlock()
		}
		if err != nil {
			return
		}
	}
}

func readLineBounded(r *bufio.Reader, maxBytes int) ([]byte, bool, error) {
	var out []byte
	exceeded := false
	for {
		frag, err := r.ReadSlice('\n')
		if !exceeded {
			if len(out)+len(frag) <= maxBytes {
				out = append(out, frag...)
			} else {
				exceeded = true
				out = nil
			}
		}
		if err == nil {
			return bytes.TrimRight(out, "\r\n"), exceeded, nil
		}
		if errors.Is(err, bufio.ErrBufferFull) {
			continue
		}
		if errors.Is(err, io.EOF) {
			if len(out) > 0 || exceeded {
				return bytes.TrimRight(out, "\r\n"), exceeded, nil
			}
			return nil, false, io.EOF
		}
		return nil, exceeded, err
	}
}

func (s *Session) readStdoutAndWait(stdout io.Reader) {
	defer close(s.doneCh)

	reader := bufio.NewReaderSize(stdout, 64*1024)
	for {
		rawLine, exceeded, err := readLineBounded(reader, maxStreamLineBytes)
		if exceeded {
			continue
		}
		if len(rawLine) > 0 {
			if ev, ok := ParseLine(string(rawLine)); ok {
				s.handleEvent(ev)
			}
		}
		if err != nil {
			break
		}
	}

	_ = s.cmd.Wait()
	s.finishAllPendingOnExit()
}

func (s *Session) updateConvIDLocked(cid string) (func(string), bool) {
	cid = strings.TrimSpace(cid)
	if cid == "" || cid == s.convID {
		return nil, false
	}
	s.convID = cid
	return s.onConvID, true
}

func (s *Session) sendProgressLocked(ts *turnState, ev TurnEvent) {
	if ts == nil || ts.closed {
		return
	}
	select {
	case ts.progress <- ev:
	default:
	}
}

func (s *Session) handleEvent(ev ParsedEvent) {
	switch ev.Kind {
	case EventInit:
		s.mu.Lock()
		s.lastUsed = time.Now()
		cb, changed := s.updateConvIDLocked(ev.ConversationID)
		s.mu.Unlock()
		if changed && cb != nil {
			cb(ev.ConversationID)
		}

	case EventThinking:
		s.mu.Lock()
		s.lastUsed = time.Now()
		cb, changed := s.updateConvIDLocked(ev.ConversationID)
		ts := s.active
		if ts != nil && !ts.closed {
			if ev.ThinkingIsDelta {
				if ts.activeThinkStep != ev.StepIndex {
					ts.thinkBuf.Reset()
					ts.activeThinkStep = ev.StepIndex
				}
				ts.thinkBuf.WriteString(ev.ThinkingText)
				clean := redact.CleanSingleLine(ts.thinkBuf.String(), 280)
				if clean != "" {
					s.sendProgressLocked(ts, TurnEvent{
						Kind:    TurnThinking,
						Text:    "💭 " + clean,
						IsDelta: true,
					})
				}
			} else {
				clean := redact.CleanSingleLine(ev.ThinkingText, 280)
				if clean != "" {
					s.sendProgressLocked(ts, TurnEvent{
						Kind: TurnThinking,
						Text: "💭 " + clean,
					})
				}
			}
		}
		s.mu.Unlock()
		if changed && cb != nil {
			cb(ev.ConversationID)
		}

	case EventProgress:
		type stepToFlush struct {
			idx      int
			text     string
			toks     int
			durSec   float64
		}
		var flushes []stepToFlush

		s.mu.Lock()
		s.lastUsed = time.Now()
		cb, changed := s.updateConvIDLocked(ev.ConversationID)
		cid := s.convID
		ts := s.active
		if ts != nil && !ts.closed {
			var keys []int
			for idx, note := range ts.stepNotes {
				if idx < ev.StepIndex && !note.flushedOut {
					keys = append(keys, idx)
				}
			}
			for idx, sb := range ts.stepText {
				if idx < ev.StepIndex && sb.Len() > 0 {
					if n, exists := ts.stepNotes[idx]; !exists {
						ts.stepNotes[idx] = &pendingStepNote{text: sb.String()}
						keys = append(keys, idx)
					} else if !n.flushedOut && n.text == "" {
						n.text = sb.String()
					}
				}
			}
			sort.Ints(keys)
			for _, idx := range keys {
				note := ts.stepNotes[idx]
				if note == nil || note.flushedOut {
					continue
				}
				note.flushedOut = true
				flushes = append(flushes, stepToFlush{
					idx:    idx,
					text:   note.text,
					toks:   note.thinkToks,
					durSec: note.durSec,
				})
			}
		}
		s.mu.Unlock()

		// Perform optional transcript lookup outside s.mu, then emit in deterministic order.
		var resolvedNotes []string
		for _, fl := range flushes {
			txt := redact.CleanSingleLine(fl.text, 280)
			if txt != "" {
				resolvedNotes = append(resolvedNotes, "🗣️ "+txt)
				continue
			}
			if fl.toks > 0 {
				if thought := lookupTranscriptThinking(cid, fl.idx); thought != "" {
					resolvedNotes = append(resolvedNotes, "💭 "+redact.CleanSingleLine(thought, 280))
				} else if fl.durSec > 0 {
					resolvedNotes = append(resolvedNotes, fmt.Sprintf("💭 Berpikir (%.1fs, %d tok)", fl.durSec, fl.toks))
				} else {
					resolvedNotes = append(resolvedNotes, fmt.Sprintf("💭 Berpikir (%d tok)", fl.toks))
				}
			}
		}

		s.mu.Lock()
		ts = s.active
		if ts != nil && !ts.closed {
			for _, noteLine := range resolvedNotes {
				s.sendProgressLocked(ts, TurnEvent{
					Kind: TurnThinking,
					Text: noteLine,
				})
			}
			var send bool
			if ev.StepIndex >= 0 {
				if prev, exists := ts.seenSteps[ev.StepIndex]; !exists || prev != ev.State {
					ts.seenSteps[ev.StepIndex] = ev.State
					send = true
				}
			} else {
				send = true
			}
			if send {
				s.sendProgressLocked(ts, TurnEvent{Kind: TurnProgress, Text: ev.Text})
			}
		}
		s.mu.Unlock()
		if changed && cb != nil {
			cb(ev.ConversationID)
		}

	case EventDelta:
		s.mu.Lock()
		s.lastUsed = time.Now()
		cb, changed := s.updateConvIDLocked(ev.ConversationID)
		ts := s.active
		if ts != nil && !ts.closed {
			ts.accumText.WriteString(ev.DeltaText)
			if ev.StepIndex >= 0 {
				sb := ts.stepText[ev.StepIndex]
				if sb == nil {
					sb = &strings.Builder{}
					ts.stepText[ev.StepIndex] = sb
				}
				sb.WriteString(ev.DeltaText)
				if ev.State == "DONE" {
					note := ts.stepNotes[ev.StepIndex]
					if note == nil {
						note = &pendingStepNote{}
						ts.stepNotes[ev.StepIndex] = note
					}
					note.text = sb.String()
					if ev.ThinkingTokens > 0 {
						note.thinkToks = ev.ThinkingTokens
					}
					if ev.DurationSec > 0 {
						note.durSec = ev.DurationSec
					}
				}
			}
		}
		s.mu.Unlock()
		if changed && cb != nil {
			cb(ev.ConversationID)
		}

	case EventStepDone:
		s.mu.Lock()
		s.lastUsed = time.Now()
		cb, changed := s.updateConvIDLocked(ev.ConversationID)
		ts := s.active
		if ts != nil && !ts.closed && ev.StepIndex >= 0 && (ev.ThinkingTokens > 0 || ev.DurationSec > 0) {
			note := ts.stepNotes[ev.StepIndex]
			if note == nil {
				note = &pendingStepNote{}
				ts.stepNotes[ev.StepIndex] = note
			}
			if sb := ts.stepText[ev.StepIndex]; sb != nil && note.text == "" {
				note.text = sb.String()
			}
			if ev.ThinkingTokens > 0 {
				note.thinkToks = ev.ThinkingTokens
			}
			if ev.DurationSec > 0 {
				note.durSec = ev.DurationSec
			}
		}
		s.mu.Unlock()
		if changed && cb != nil {
			cb(ev.ConversationID)
		}

	case EventResult:
		s.mu.Lock()
		s.lastUsed = time.Now()
		cb, changed := s.updateConvIDLocked(ev.ConversationID)
		cid := s.convID
		ts := s.active
		if ts != nil {
			if len(s.queue) > 0 {
				s.active = s.queue[0]
				s.queue = s.queue[1:]
			} else {
				s.active = nil
			}
			if !ts.closed {
				ts.closed = true
				close(ts.progress)
				if ev.Status == "ERROR" {
					errMsg := redact.RedactSensitive(ev.Error)
					if errMsg == "" {
						errMsg = "AGY mengembalikan error."
					}
					ts.done <- TurnEvent{
						Kind:           TurnError,
						ConversationID: cid,
						Err:            errMsg,
					}
				} else if ev.Status == "CANCELED" || ev.Status == "CANCELLED" {
					ts.done <- TurnEvent{
						Kind:           TurnStopped,
						ConversationID: cid,
					}
				} else {
					resp := ev.Response
					if strings.TrimSpace(resp) == "" {
						resp = ts.accumText.String()
					}
					ts.done <- TurnEvent{
						Kind:           TurnDone,
						ConversationID: cid,
						Response:       resp,
					}
				}
				close(ts.done)
			}
		}
		s.mu.Unlock()
		if changed && cb != nil {
			cb(ev.ConversationID)
		}
	}
}

func (s *Session) finishAllPendingOnExit() {
	s.mu.Lock()
	s.alive = false
	stopped := s.stoppedByUser
	cid := s.convID
	var pending []*turnState
	if s.active != nil {
		pending = append(pending, s.active)
		s.active = nil
	}
	if len(s.queue) > 0 {
		pending = append(pending, s.queue...)
		s.queue = nil
	}
	for _, ts := range pending {
		if ts.closed {
			continue
		}
		ts.closed = true
		close(ts.progress)
		if stopped {
			ts.done <- TurnEvent{Kind: TurnStopped, ConversationID: cid}
		} else {
			tail := s.ErrTail()
			msg := "Stream AGY terputus."
			if tail != "" {
				msg = fmt.Sprintf("AGY berhenti (%s).", tail)
			}
			ts.done <- TurnEvent{Kind: TurnError, ConversationID: cid, Err: msg}
		}
		close(ts.done)
	}
	s.mu.Unlock()
}
