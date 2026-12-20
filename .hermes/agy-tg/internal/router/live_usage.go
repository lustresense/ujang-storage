package router

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"os"
	"strconv"
	"strings"
	"sync"
	"time"

	"agy-tg/internal/config"
	"agy-tg/internal/state"
	"agy-tg/internal/telegram"
)

const (
	liveUsageKVKey          = "live_usage_targets_v1"
	defaultUsagePollPeriod  = 10 * time.Second
	defaultUsageIdleTimeout = 30 * time.Minute
	telegramEditMaxAge      = 47*time.Hour + 50*time.Minute
)

type liveUsageTarget struct {
	Chat            string `json:"chat"`
	Thread          string `json:"thread"`
	MessageID       int64  `json:"message_id"`
	CreatedUnix     int64  `json:"created_unix"`
	LastActiveUnix  int64  `json:"last_active_unix"`
	LastRaw         string `json:"last_raw,omitempty"`
	LastFingerprint string `json:"last_fp,omitempty"`
	LastText        string `json:"last_text,omitempty"`
}

func usageTargetKey(chat, thread string) string {
	return chat + ":" + thread
}

// LiveUsageManager maintains auto-refreshing diff-only `/agy usage` bubbles
// in Telegram for both standalone (`serve`) and socket (`serve-socket`) modes.
type LiveUsageManager struct {
	cfg          config.Config
	store        *state.Store
	sender       telegram.Sender
	pollInterval time.Duration
	idleTTL      time.Duration
	maxMsgAge    time.Duration
	nowFn        func() time.Time
	busyFn       func() bool

	mu      sync.Mutex
	targets map[string]*liveUsageTarget
	wakeCh  chan struct{}
}

func envDurationSeconds(name string, fallback time.Duration) time.Duration {
	if raw := strings.TrimSpace(os.Getenv(name)); raw != "" {
		if n, err := strconv.Atoi(raw); err == nil && n > 0 {
			return time.Duration(n) * time.Second
		}
	}
	return fallback
}

func envDurationMinutes(name string, fallback time.Duration) time.Duration {
	if raw := strings.TrimSpace(os.Getenv(name)); raw != "" {
		if n, err := strconv.Atoi(raw); err == nil && n > 0 {
			return time.Duration(n) * time.Minute
		}
	}
	return fallback
}

// NewLiveUsageManager initializes a LiveUsageManager and restores persisted targets from SQLite.
func NewLiveUsageManager(cfg config.Config, store *state.Store, sender telegram.Sender) *LiveUsageManager {
	m := &LiveUsageManager{
		cfg:          cfg,
		store:        store,
		sender:       sender,
		pollInterval: envDurationSeconds("AGY_TG_USAGE_POLL_SEC", defaultUsagePollPeriod),
		idleTTL:      envDurationMinutes("AGY_TG_USAGE_IDLE_MIN", defaultUsageIdleTimeout),
		maxMsgAge:    telegramEditMaxAge,
		nowFn:        time.Now,
		targets:      make(map[string]*liveUsageTarget),
		wakeCh:       make(chan struct{}, 1),
	}
	m.load()
	return m
}

// SetBusyFn configures an optional predicate that pauses polling edits while a turn streams.
func (m *LiveUsageManager) SetBusyFn(fn func() bool) {
	m.mu.Lock()
	m.busyFn = fn
	m.mu.Unlock()
}

// SetSender updates the Telegram sender used for live usage updates.
func (m *LiveUsageManager) SetSender(s telegram.Sender) {
	m.mu.Lock()
	m.sender = s
	m.mu.Unlock()
}

// SetTestControls overrides poll interval, idle timeout, and clock function in unit tests.
func (m *LiveUsageManager) SetTestControls(pollInterval, idleTTL time.Duration, nowFn func() time.Time) {
	m.mu.Lock()
	if pollInterval > 0 {
		m.pollInterval = pollInterval
	}
	if idleTTL > 0 {
		m.idleTTL = idleTTL
	}
	if nowFn != nil {
		m.nowFn = nowFn
	}
	m.mu.Unlock()
}

func (m *LiveUsageManager) load() {
	if m.store == nil {
		return
	}
	raw, err := m.store.GetKV(liveUsageKVKey)
	if err != nil || strings.TrimSpace(raw) == "" {
		return
	}
	var saved []*liveUsageTarget
	if err := json.Unmarshal([]byte(raw), &saved); err != nil {
		return
	}
	now := m.nowFn()
	for _, t := range saved {
		if t == nil || t.Chat == "" || t.MessageID <= 0 {
			continue
		}
		if now.Sub(time.Unix(t.CreatedUnix, 0)) >= m.maxMsgAge {
			continue
		}
		k := usageTargetKey(t.Chat, t.Thread)
		m.targets[k] = t
	}
}

// saveLocked persists m.targets to SQLite kv; caller must hold m.mu.
func (m *LiveUsageManager) saveLocked() {
	if m.store == nil {
		return
	}
	list := make([]*liveUsageTarget, 0, len(m.targets))
	for _, t := range m.targets {
		copyVal := *t
		list = append(list, &copyVal)
	}
	b, err := json.Marshal(list)
	if err != nil {
		return
	}
	_ = m.store.SetKV(liveUsageKVKey, string(b))
}

func (m *LiveUsageManager) currentSender() telegram.Sender {
	m.mu.Lock()
	defer m.mu.Unlock()
	return m.sender
}

// HasTargets reports whether any topic currently has an active live usage bubble.
func (m *LiveUsageManager) HasTargets() bool {
	m.mu.Lock()
	defer m.mu.Unlock()
	return len(m.targets) > 0
}

func (m *LiveUsageManager) activeFooter(now time.Time) string {
	return fmt.Sprintf("🟢 *Live · %s*", FormatWIBClockSec(now))
}

func (m *LiveUsageManager) retiredFooter(reason string, now time.Time) string {
	return fmt.Sprintf("⚪ *%s · %s*", reason, FormatWIBClock(now))
}

func formatUsageSnapshotBestEffort(raw string, now time.Time, footer string) string {
	if strings.TrimSpace(raw) != "" {
		if txt, err := FormatLiveUsageOutput([]byte(raw), now, footer); err == nil {
			return txt
		}
	}
	return ""
}

func isPermanentEditErr(err error) bool {
	if err == nil {
		return false
	}
	low := strings.ToLower(err.Error())
	for _, marker := range []string{
		"message to edit not found",
		"message_id_invalid",
		"message can't be edited",
		"chat not found",
		"message identifier is not specified",
	} {
		if strings.Contains(low, marker) {
			return true
		}
	}
	return false
}

// Trigger handles `/agy usage` and `/agy usage off`.
// When handledDirectly is true, the Go daemon already sent the live Telegram bubble directly.
func (m *LiveUsageManager) Trigger(ctx context.Context, chat, thread, arg string) (handledDirectly bool, replyText string, err error) {
	trimmed := strings.ToLower(strings.TrimSpace(arg))
	if trimmed == "off" || trimmed == "stop" {
		m.stopTopic(ctx, chat, thread)
		return false, "Live /agy usage dihentikan di topic ini.", nil
	}
	if trimmed != "" && trimmed != "on" && trimmed != "live" {
		return false, "Pakai `/agy usage` untuk mulai live atau `/agy usage off` untuk berhenti.", nil
	}

	rawBytes, err := FetchUsageRaw(ctx, m.cfg.AgyBinary, m.cfg.HomeDir)
	if err != nil {
		return false, "", err
	}

	m.mu.Lock()
	now := m.nowFn()
	sender := m.sender
	m.mu.Unlock()
	if sender == nil {
		txt, fmtErr := FormatUsageOutput(rawBytes, now)
		return false, txt, fmtErr
	}

	footer := m.activeFooter(now)
	liveText, fmtErr := FormatLiveUsageOutput(rawBytes, now, footer)
	if fmtErr != nil {
		return false, "", fmtErr
	}

	msgID, sendErr := sender.SendMessage(ctx, chat, thread, liveText, true, true)
	if sendErr != nil || msgID <= 0 {
		log.Printf("live_usage direct send failed (%v); falling back to plain text", sendErr)
		plain, pErr := FormatUsageOutput(rawBytes, now)
		if pErr != nil {
			return false, "", pErr
		}
		return false, plain, nil
	}

	key := usageTargetKey(chat, thread)
	var oldTarget *liveUsageTarget

	m.mu.Lock()
	if prev, ok := m.targets[key]; ok && prev != nil && prev.MessageID != msgID {
		copyOld := *prev
		oldTarget = &copyOld
	}
	m.targets[key] = &liveUsageTarget{
		Chat:            chat,
		Thread:          thread,
		MessageID:       msgID,
		CreatedUnix:     now.Unix(),
		LastActiveUnix:  now.Unix(),
		LastRaw:         string(rawBytes),
		LastFingerprint: UsageFingerprint(rawBytes),
		LastText:        liveText,
	}
	m.saveLocked()
	m.mu.Unlock()

	if oldTarget != nil {
		if snap := formatUsageSnapshotBestEffort(oldTarget.LastRaw, now, m.retiredFooter("Snapshot digantikan", now)); snap != "" {
			ectx, cancel := context.WithTimeout(ctx, 10*time.Second)
			_ = sender.EditMessage(ectx, oldTarget.Chat, oldTarget.MessageID, snap, true)
			cancel()
		}
	}

	log.Printf("live_usage started chat=%s thread=%s msg_id=%d", chat, thread, msgID)
	return true, "", nil
}

func (m *LiveUsageManager) stopTopic(ctx context.Context, chat, thread string) {
	key := usageTargetKey(chat, thread)
	m.mu.Lock()
	old := m.targets[key]
	if old != nil {
		delete(m.targets, key)
		m.saveLocked()
	}
	sender := m.sender
	now := m.nowFn()
	m.mu.Unlock()

	if old != nil && sender != nil {
		if snap := formatUsageSnapshotBestEffort(old.LastRaw, now, m.retiredFooter("Live dimatikan", now)); snap != "" {
			ectx, cancel := context.WithTimeout(ctx, 10*time.Second)
			_ = sender.EditMessage(ectx, old.Chat, old.MessageID, snap, true)
			cancel()
		}
	}
}

// RecordActivityAndWake extends the idle window of an active topic usage bubble and optionally
// wakes the background fetcher immediately (e.g. right after an AGY turn finishes).
func (m *LiveUsageManager) RecordActivityAndWake(chat, thread string, wake bool) {
	key := usageTargetKey(chat, thread)

	m.mu.Lock()
	now := m.nowFn().Unix()
	if t, ok := m.targets[key]; ok && t != nil {
		if now-t.LastActiveUnix >= 5 {
			t.LastActiveUnix = now
			m.saveLocked()
		}
	}
	hasAny := len(m.targets) > 0
	m.mu.Unlock()

	if wake && hasAny {
		select {
		case m.wakeCh <- struct{}{}:
		default:
		}
	}
}

// RunLoop polls active live usage targets until ctx is canceled.
func (m *LiveUsageManager) RunLoop(ctx context.Context) {
	m.mu.Lock()
	period := m.pollInterval
	m.mu.Unlock()
	if period <= 0 {
		period = defaultUsagePollPeriod
	}
	ticker := time.NewTicker(period)
	defer ticker.Stop()

	for {
		select {
		case <-ctx.Done():
			return
		case <-ticker.C:
			m.mu.Lock()
			busyFn := m.busyFn
			m.mu.Unlock()
			if busyFn != nil && busyFn() {
				continue
			}
			m.TickOnce(ctx)
		case <-m.wakeCh:
			m.TickOnce(ctx)
		}
	}
}

// TickOnce evaluates expiry/idle states and refreshes changed live usage bubbles once.
func (m *LiveUsageManager) TickOnce(ctx context.Context) {
	sender := m.currentSender()
	if sender == nil || !m.HasTargets() || ctx.Err() != nil {
		return
	}

	m.mu.Lock()
	now := m.nowFn()
	idleTTL := m.idleTTL
	maxMsgAge := m.maxMsgAge
	type retiredItem struct {
		target liveUsageTarget
		footer string
	}
	var retired []retiredItem
	var active []liveUsageTarget

	changed := false
	for k, t := range m.targets {
		if t == nil {
			delete(m.targets, k)
			changed = true
			continue
		}
		createdAt := time.Unix(t.CreatedUnix, 0)
		lastActive := time.Unix(t.LastActiveUnix, 0)
		switch {
		case now.Sub(createdAt) >= maxMsgAge:
			retired = append(retired, retiredItem{
				target: *t,
				footer: fmt.Sprintf("⏹ *Live selesai (batas edit 48 jam) · %s*", FormatWIBClock(now)),
			})
			delete(m.targets, k)
			changed = true
		case now.Sub(lastActive) >= idleTTL:
			mins := int(idleTTL.Minutes())
			retired = append(retired, retiredItem{
				target: *t,
				footer: fmt.Sprintf("⏸ *Live dijeda (idle %d mnt · ketik /agy usage untuk lanjut) · %s*", mins, FormatWIBClock(now)),
			})
			delete(m.targets, k)
			changed = true
		default:
			active = append(active, *t)
		}
	}
	if changed {
		m.saveLocked()
	}
	m.mu.Unlock()

	for _, item := range retired {
		if ctx.Err() != nil {
			return
		}
		if snap := formatUsageSnapshotBestEffort(item.target.LastRaw, now, item.footer); snap != "" {
			ectx, cancel := context.WithTimeout(ctx, 10*time.Second)
			_ = sender.EditMessage(ectx, item.target.Chat, item.target.MessageID, snap, true)
			cancel()
		}
	}

	if len(active) == 0 || ctx.Err() != nil {
		return
	}

	rawBytes, err := FetchUsageRaw(ctx, m.cfg.AgyBinary, m.cfg.HomeDir)
	if err != nil {
		log.Printf("live_usage refresh skipped: %v", err)
		return
	}

	m.mu.Lock()
	fetchNow := m.nowFn()
	m.mu.Unlock()
	fp := UsageFingerprint(rawBytes)
	if strings.TrimSpace(fp) == "" {
		return
	}
	newText, err := FormatLiveUsageOutput(rawBytes, fetchNow, m.activeFooter(fetchNow))
	if err != nil {
		return
	}

	rawStr := string(rawBytes)
	for _, snap := range active {
		if ctx.Err() != nil {
			return
		}
		key := usageTargetKey(snap.Chat, snap.Thread)

		m.mu.Lock()
		cur := m.targets[key]
		if cur == nil || cur.MessageID != snap.MessageID {
			m.mu.Unlock()
			continue
		}
		if fp != "" && fp != cur.LastFingerprint {
			cur.LastActiveUnix = fetchNow.Unix()
			m.saveLocked()
		}
		needEdit := newText != cur.LastText
		m.mu.Unlock()

		if !needEdit {
			continue
		}

		ectx, cancel := context.WithTimeout(ctx, 10*time.Second)
		editErr := sender.EditMessage(ectx, snap.Chat, snap.MessageID, newText, true)
		cancel()

		if isPermanentEditErr(editErr) {
			log.Printf("live_usage dropping uneditable bubble chat=%s thread=%s msg_id=%d err=%v", snap.Chat, snap.Thread, snap.MessageID, editErr)
			m.mu.Lock()
			if cur2 := m.targets[key]; cur2 != nil && cur2.MessageID == snap.MessageID {
				delete(m.targets, key)
				m.saveLocked()
			}
			m.mu.Unlock()
			continue
		}
		if editErr != nil {
			log.Printf("live_usage edit failed chat=%s thread=%s msg_id=%d err=%v", snap.Chat, snap.Thread, snap.MessageID, editErr)
			continue
		}

		m.mu.Lock()
		if cur2 := m.targets[key]; cur2 != nil && cur2.MessageID == snap.MessageID {
			cur2.LastRaw = rawStr
			cur2.LastFingerprint = fp
			cur2.LastText = newText
			m.saveLocked()
		}
		m.mu.Unlock()
	}
}
