package router

import (
	"context"
	"fmt"
	"log"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"agy-tg/internal/config"
	"agy-tg/internal/fallback"
	"agy-tg/internal/redact"
	"agy-tg/internal/state"
	"agy-tg/internal/streamcli"
	"agy-tg/internal/telegram"
)

type runningEntry struct {
	pid int
	seq uint64
}

// Dispatcher routes authorized Telegram messages to persistent non-ACP AGY
// stream-json sessions, slash-command handlers, or the optional 9Router fallback.
type Dispatcher struct {
	cfg      config.Config
	store    *state.Store
	sender   telegram.Sender
	fallback *fallback.Client
	usage    *LiveUsageManager

	mu          sync.Mutex
	sessions    map[string]*streamcli.Session
	running     map[string]runningEntry
	acquiring   map[string]int
	stopGen     map[string]uint64
	gates       map[string]*sync.Mutex
	uiProjCache map[string][]ProjectCandidate
	jobSeq      atomic.Uint64
}

// NewDispatcher constructs a standalone Dispatcher with its backing state store and Telegram sender.
func NewDispatcher(cfg config.Config, store *state.Store, sender telegram.Sender, fb *fallback.Client) *Dispatcher {
	d := &Dispatcher{
		cfg:         cfg,
		store:       store,
		sender:      sender,
		fallback:    fb,
		sessions:    make(map[string]*streamcli.Session),
		running:     make(map[string]runningEntry),
		acquiring:   make(map[string]int),
		stopGen:     make(map[string]uint64),
		gates:       make(map[string]*sync.Mutex),
		uiProjCache: make(map[string][]ProjectCandidate),
	}
	d.usage = NewLiveUsageManager(cfg, store, sender)
	d.usage.SetBusyFn(d.hasAnyActiveTurn)
	return d
}

// StartLiveUsage runs the background live `/agy usage` updater until ctx is canceled.
func (d *Dispatcher) StartLiveUsage(ctx context.Context) {
	if d.usage != nil {
		go d.usage.RunLoop(ctx)
	}
}

// Shutdown terminates all live non-ACP `streamcli` child process trees cleanly.
func (d *Dispatcher) Shutdown() {
	d.mu.Lock()
	sessions := make([]*streamcli.Session, 0, len(d.sessions))
	for k, s := range d.sessions {
		sessions = append(sessions, s)
		delete(d.sessions, k)
		d.stopGen[k]++
	}
	d.running = make(map[string]runningEntry)
	d.mu.Unlock()

	for _, s := range sessions {
		s.Kill()
	}
}

// ReapIdleSessions closes warm non-ACP child processes that have no active turn
// and have been idle longer than maxIdle while preserving conversation continuity
// in state.json (`--conversation`).
func (d *Dispatcher) ReapIdleSessions(maxIdle time.Duration) int {
	if maxIdle <= 0 {
		return 0
	}
	d.mu.Lock()
	var victims []*streamcli.Session
	for k, s := range d.sessions {
		if _, busy := d.running[k]; busy || d.acquiring[k] > 0 || s.HasActiveTurn() {
			continue
		}
		if !s.IsAlive() || s.IdleDuration() >= maxIdle {
			victims = append(victims, s)
			delete(d.sessions, k)
		}
	}
	d.mu.Unlock()

	for _, s := range victims {
		s.Kill()
	}
	return len(victims)
}

// StartIdleReaper periodically reaps idle child processes and expired inbound
// cache files until ctx is canceled.
func (d *Dispatcher) StartIdleReaper(ctx context.Context, maxIdle time.Duration) {
	if maxIdle <= 0 {
		return
	}
	interval := time.Minute
	if maxIdle < interval {
		interval = maxIdle
	}
	lastCacheClean := time.Now()
	go func() {
		ticker := time.NewTicker(interval)
		defer ticker.Stop()
		for {
			select {
			case <-ctx.Done():
				return
			case <-ticker.C:
				if n := d.ReapIdleSessions(maxIdle); n > 0 {
					log.Printf("reaped %d idle AGY stream-json session(s) to free RAM", n)
				}
				if time.Since(lastCacheClean) >= time.Hour {
					lastCacheClean = time.Now()
					if removed := CleanInboundCache(d.cfg.CacheDir, 7*24*time.Hour); removed > 0 {
						log.Printf("cleaned %d expired inbound cache file(s)", removed)
					}
					if d.store != nil {
						if pruned, err := d.store.PruneOldRows(10000); err == nil && pruned > 0 {
							log.Printf("pruned %d old state processed/job entries", pruned)
						}
					}
				}
			}
		}
	}()
}

// CleanInboundCache removes regular files older than maxAge inside CacheDir/inbound.
func CleanInboundCache(cacheDir string, maxAge time.Duration) int {
	if cacheDir == "" || maxAge <= 0 {
		return 0
	}
	dir := filepath.Join(cacheDir, "inbound")
	entries, err := os.ReadDir(dir)
	if err != nil {
		return 0
	}
	cutoff := time.Now().Add(-maxAge)
	removed := 0
	for _, entry := range entries {
		if entry.IsDir() || entry.Type()&os.ModeSymlink != 0 {
			continue
		}
		info, err := entry.Info()
		if err != nil || !info.Mode().IsRegular() {
			continue
		}
		if info.ModTime().Before(cutoff) {
			if err := os.Remove(filepath.Join(dir, entry.Name())); err == nil {
				removed++
			}
		}
	}
	return removed
}

// IsFastStop reports whether msg is an authorized stop command (`/agy stop` or `/stop`)
// that should bypass per-topic ingress queues immediately.
func (d *Dispatcher) IsFastStop(msg *telegram.Message) bool {
	if !telegram.Authorized(msg, d.cfg.OwnerID, d.cfg.AllowedChats) {
		return false
	}
	rawCmd := msg.Text
	if strings.TrimSpace(rawCmd) == "" {
		rawCmd = msg.Caption
	}
	rawCmd = telegram.StripBotMention(rawCmd, d.cfg.BotUsername)
	if telegram.MatchesAgyCommand(msg) {
		return ParseCommand(telegram.StripAgyCommand(rawCmd)).Kind == ActionStop
	}
	if d.cfg.DirectSlash {
		if act, ok := ParseDirectSlashCommand(rawCmd); ok {
			return act.Kind == ActionStop
		}
	}
	return false
}

// HandleMessage processes one incoming Telegram message end-to-end synchronously.
func (d *Dispatcher) HandleMessage(ctx context.Context, msg *telegram.Message) {
	if done := d.StartOrdered(ctx, msg); done != nil {
		<-done
	}
}

// StartOrdered runs ingress, claim, control commands, and turn start deterministically
// in arrival order, returning an async completion channel when a prompt/fallback turn
// was launched in the background.
func (d *Dispatcher) StartOrdered(ctx context.Context, msg *telegram.Message) <-chan struct{} {
	if !telegram.Authorized(msg, d.cfg.OwnerID, d.cfg.AllowedChats) {
		return nil
	}

	user := strconv.FormatInt(msg.From.ID, 10)
	chat := strconv.FormatInt(msg.Chat.ID, 10)
	thread := telegram.NormalizeThread(msg)
	msgID := strconv.FormatInt(msg.MessageID, 10)

	project, ok := Classify(chat, thread, d.cfg.AllowedChats)
	if !ok {
		return nil
	}
	project, workDir := ResolveTopicWorkDir(d.store, d.cfg, user, chat, thread, msg, project)

	claimed, err := d.store.ClaimMessage(chat, msgID)
	if err != nil {
		_, _ = d.sender.SendMessage(ctx, chat, thread, "Indeks tidak tersedia.", false, true)
		return nil
	}
	if !claimed {
		return nil
	}
	for _, extraID := range msg.ExtraMessageIDs {
		_, _ = d.store.ClaimMessage(chat, strconv.FormatInt(extraID, 10))
	}

	// Pure forum topic creation/rename service events only record topic metadata.
	if (msg.ForumTopicCreated != nil || msg.ForumTopicEdited != nil) &&
		strings.TrimSpace(msg.Text) == "" && strings.TrimSpace(msg.Caption) == "" && !msg.HasMedia() {
		log.Printf("topic metadata updated chat=%s thread=%s project=%s workDir=%s", chat, thread, project, workDir)
		return nil
	}

	topicKey := fmt.Sprintf("%s:%s:%s", user, chat, thread)
	explicit := telegram.MatchesAgyCommand(msg)

	if !explicit {
		rawText := strings.TrimSpace(msg.Text)
		rawCap := strings.TrimSpace(msg.Caption)
		enabled, enabledErr := d.store.IsEnabledDefault(user, chat, thread, d.cfg.DefaultStickyOn)

		slashSrc := ""
		if !msg.HasMedia() && strings.HasPrefix(rawText, "/") {
			slashSrc = rawText
		} else if strings.HasPrefix(rawCap, "/") {
			slashSrc = rawCap
		}
		if d.cfg.DirectSlash && slashSrc != "" {
			cleanedSlash := telegram.StripBotMention(slashSrc, d.cfg.BotUsername)
			if act, isDirect := ParseDirectSlashCommand(cleanedSlash); isDirect {
				log.Printf("msg chat=%s thread=%s msg=%s project=%s direct=true action=%d", chat, thread, msgID, project, act.Kind)
				d.dispatchAction(ctx, act, project, workDir, topicKey, user, chat, thread, msgID)
				return nil
			}
		}
		if cmd, isSlashCmd := isTelegramSlashCommand(slashSrc); isSlashCmd {
			switch cmd {
			case "/help", "/start":
				d.sendWithOptionalMarkup(ctx, chat, thread, HelpText, d.dashboardMarkup(user, chat, thread))
				return nil
			case "/new", "/stop", "/status", "/usage", "/model", "/sessions", "/resume", "/on", "/off":
				if enabledErr == nil && enabled {
					_, _ = d.sender.SendMessage(ctx, chat, thread, "Pakai prefix /agy (mis. /agy status, /agy new).", false, true)
				}
				return nil
			default:
				if enabledErr != nil || !enabled {
					return nil
				}
			}
		}

		if enabledErr != nil || !enabled {
			log.Printf("msg chat=%s thread=%s msg=%s project=%s route=fallback", chat, thread, msgID, project)
			done := make(chan struct{})
			go func() {
				defer close(done)
				d.handleFallback(ctx, topicKey, chat, thread, msg)
			}()
			return done
		}
	}

	var action Action
	if explicit {
		rawCmd := msg.Text
		if strings.TrimSpace(rawCmd) == "" {
			rawCmd = msg.Caption
		}
		rawCmd = telegram.StripBotMention(rawCmd, d.cfg.BotUsername)
		rawCmd = telegram.StripAgyCommand(rawCmd)
		action = ParseCommand(rawCmd)
		if action.Kind == ActionHelp && strings.TrimSpace(rawCmd) == "" && (msg.HasMedia() || hasExplicitReply(msg)) {
			action = Action{Kind: ActionPrompt, HasArg: true, Arg: ""}
		}
		if action.Kind != ActionPrompt {
			log.Printf("msg chat=%s thread=%s msg=%s project=%s explicit=true action=%d", chat, thread, msgID, project, action.Kind)
			d.dispatchAction(ctx, action, project, workDir, topicKey, user, chat, thread, msgID)
			return nil
		}
	}

	promptText, mediaErr := d.buildPromptText(ctx, msg, explicit, chat, msgID, true)
	if mediaErr != nil && strings.TrimSpace(promptText) == "" {
		_, _ = d.sender.SendMessage(ctx, chat, thread, "Gagal mengunduh lampiran dari Telegram: "+mediaErr.Error(), false, true)
		return nil
	}
	log.Printf("msg chat=%s thread=%s msg=%s project=%s workDir=%s explicit=%v action=prompt media_group=%q", chat, thread, msgID, project, workDir, explicit, msg.MediaGroupID)
	return d.startPromptOrdered(ctx, topicKey, workDir, user, chat, thread, msgID, strings.TrimSpace(promptText))
}

func isSlashCommandIdent(s string) bool {
	if s == "" || len(s) > 64 {
		return false
	}
	for i := 0; i < len(s); i++ {
		c := s[i]
		isValid := (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_'
		if !isValid {
			return false
		}
	}
	return true
}

func isTelegramSlashCommand(s string) (string, bool) {
	fields := strings.Fields(s)
	if len(fields) == 0 || !strings.HasPrefix(fields[0], "/") {
		return "", false
	}
	tok := fields[0][1:]
	if tok == "" {
		return "", false
	}
	if name, bot, hasAt := strings.Cut(tok, "@"); hasAt {
		if name == "" || bot == "" || !isSlashCommandIdent(bot) {
			return "", false
		}
		tok = name
	}
	if !isSlashCommandIdent(tok) {
		return "", false
	}
	return "/" + strings.ToLower(tok), true
}

func hasExplicitReply(msg *telegram.Message) bool {
	return msg != nil && msg.ReplyToMessage != nil && (msg.MessageThreadID == 0 || msg.ReplyToMessage.MessageID != msg.MessageThreadID)
}

func (d *Dispatcher) recordUserReplyTS(chat, thread string) {
	nowTS := strconv.FormatInt(time.Now().Unix(), 10)
	_ = d.store.SetKV("last_user_msg_ts:"+chat+":"+thread, nowTS)
	_ = d.store.SetKV("last_user_msg_ts:"+chat, nowTS)
	_ = d.store.SetKV("last_user_msg_ts", nowTS)
}

func looksLikeSessionUUID(s string) bool {
	s = strings.TrimSpace(s)
	return len(s) >= 24 && strings.Contains(s, "-") && !strings.ContainsAny(s, " \t\r\n/\\")
}

func (d *Dispatcher) dispatchAction(ctx context.Context, action Action, project, workDir, key, user, chat, thread, msgID string) {
	replyPlain := func(text string) {
		_, _ = d.sender.SendMessage(ctx, chat, thread, text, false, true)
	}

	switch action.Kind {
	case ActionHelp:
		d.sendWithOptionalMarkup(ctx, chat, thread, HelpText, d.dashboardMarkup(user, chat, thread))

	case ActionMenu, ActionStatus:
		txt := d.formatStatusText(project, workDir, key, user, chat, thread)
		d.sendWithOptionalMarkup(ctx, chat, thread, txt, d.dashboardMarkup(user, chat, thread))

	case ActionOn:
		if err := d.store.SetEnabled(user, chat, thread, true); err != nil {
			replyPlain("Gagal menyimpan mode topic.")
			return
		}
		replyPlain("Mode sticky AGY AKTIF di topic ini. Chat biasa langsung masuk ke AGY; pakai /agy off untuk nonaktifkan sticky mode.")

	case ActionOff:
		if err := d.store.SetEnabled(user, chat, thread, false); err != nil {
			replyPlain("Gagal menyimpan mode topic.")
			return
		}
		if d.fallback != nil {
			replyPlain("Mode sticky AGY NONAKTIF. Chat biasa masuk fallback 9Router; pakai /agy <pesan> atau /agy on untuk AGY.")
		} else {
			replyPlain("Mode sticky AGY NONAKTIF (mode standby). Pakai /agy <pesan> atau /agy on untuk AGY.")
		}

	case ActionSessions:
		txt, markup := d.buildSessionsView(project, user, chat, thread)
		d.sendWithOptionalMarkup(ctx, chat, thread, txt, markup)

	case ActionStop:
		wasRunning, sess := d.stopTopic(key)
		if sess != nil {
			hadActive := wasRunning || sess.HasActiveTurn()
			sess.StopByUser()
			if hadActive {
				replyPlain("Sinyal stop dikirim.")
			} else {
				replyPlain("Stream AGY dihentikan.")
			}
		} else if wasRunning {
			replyPlain("Sinyal stop dikirim.")
		} else {
			replyPlain("Tidak ada proses AGY aktif.")
		}

	case ActionNew:
		gate := d.topicGate(key)
		if !gate.TryLock() {
			replyPlain("AGY masih berjalan.")
			return
		}
		defer gate.Unlock()
		if d.isTopicBusy(key) {
			replyPlain("AGY masih berjalan.")
			return
		}
		d.dropSession(key)
		if d.fallback != nil {
			d.fallback.ResetTopic(key)
		}
		if err := d.store.ClearCurrent(user, chat, thread); err != nil {
			replyPlain("Gagal memperbarui indeks.")
			return
		}
		replyPlain("Sesi berikutnya akan baru; sesi lama tetap tersimpan.")

	case ActionResume:
		gate := d.topicGate(key)
		if !gate.TryLock() {
			replyPlain("AGY masih berjalan.")
			return
		}
		defer gate.Unlock()
		if d.isTopicBusy(key) {
			replyPlain("AGY masih berjalan.")
			return
		}
		arg := strings.TrimSpace(action.Arg)
		sessions, _ := d.store.Sessions(user, chat, thread)
		idx, err := strconv.Atoi(arg)
		var chosen string
		if err == nil && idx >= 1 && idx <= len(sessions) {
			chosen = sessions[idx-1]
			if err := d.store.Resume(user, chat, thread, chosen); err != nil {
				replyPlain(fmt.Sprintf("Pilih nomor sesi: /agy resume <nomor>\n%s", d.formatSessionList(user, chat, thread)))
				return
			}
		} else if looksLikeSessionUUID(arg) {
			chosen = arg
			if err := d.store.Record(user, chat, thread, chosen); err != nil {
				replyPlain("Gagal memperbarui indeks sesi.")
				return
			}
		} else {
			replyPlain(fmt.Sprintf("Pilih nomor sesi: /agy resume <nomor>\n%s", d.formatSessionList(user, chat, thread)))
			return
		}
		d.dropSession(key)
		replyPlain(fmt.Sprintf("Sesi %s aktif.", chosen))

	case ActionModel:
		if !action.HasArg {
			txt, markup := d.buildModelView(user, chat, thread)
			d.sendWithOptionalMarkup(ctx, chat, thread, txt, markup)
			return
		}
		if strings.EqualFold(strings.TrimSpace(action.Arg), "list") {
			txt, err := ListModels(ctx, d.cfg.AgyBinary, workDir)
			if err != nil {
				replyPlain(err.Error())
				return
			}
			replyPlain(txt)
			return
		}
		gate := d.topicGate(key)
		if !gate.TryLock() {
			replyPlain("AGY masih berjalan.")
			return
		}
		defer gate.Unlock()
		if d.isTopicBusy(key) {
			replyPlain("AGY masih berjalan.")
			return
		}
		resolved, isKnownAlias, err := ResolveModelWithMeta(action.Arg)
		if err != nil {
			replyPlain(err.Error())
			return
		}
		if !isKnownAlias && resolved != nil {
			if err := ValidateRawModelAgainstCLI(ctx, d.cfg.AgyBinary, workDir, *resolved); err != nil {
				replyPlain(err.Error())
				return
			}
		}
		d.dropSession(key)
		if err := d.store.SetModel(user, chat, thread, resolved); err != nil {
			replyPlain("Gagal memperbarui model.")
			return
		}
		if resolved == nil {
			replyPlain("Model AGY dikembalikan ke default.")
		} else {
			replyPlain(fmt.Sprintf("Model AGY diset ke: %s", *resolved))
		}

	case ActionProject:
		if !action.HasArg {
			txt, markup := d.buildProjectView(key, project, workDir)
			d.sendWithOptionalMarkup(ctx, chat, thread, txt, markup)
			return
		}
		gate := d.topicGate(key)
		if !gate.TryLock() {
			replyPlain("AGY masih berjalan.")
			return
		}
		defer gate.Unlock()
		if d.isTopicBusy(key) {
			replyPlain("AGY masih berjalan.")
			return
		}
		argLow := strings.ToLower(strings.TrimSpace(action.Arg))
		if argLow == "default" || argLow == "reset" || argLow == "home" {
			d.dropSession(key)
			if err := d.store.SetProjectDir(user, chat, thread, ""); err != nil {
				replyPlain("Gagal mereset folder project.")
				return
			}
			replyPlain(fmt.Sprintf("Folder project dikembalikan ke default (%s).", d.cfg.HomeDir))
			return
		}
		targetDir, err := ResolveProjectSelection(d.cfg, action.Arg)
		if err != nil {
			replyPlain(err.Error())
			return
		}
		d.dropSession(key)
		if err := d.store.SetProjectDir(user, chat, thread, targetDir); err != nil {
			replyPlain("Gagal menyimpan folder project.")
			return
		}
		replyPlain(fmt.Sprintf("📁 Folder project topic ini diset ke: %s", targetDir))

	case ActionReasoning:
		if !action.HasArg {
			cur, _ := d.store.IsReasoningDefault(user, chat, thread, d.cfg.DefaultReasoning)
			stateStr := "OFF"
			if cur {
				stateStr = "ON"
			}
			replyPlain(fmt.Sprintf("Reasoning live saat tool call: %s\nPakai /reasoning on | /reasoning off | /reasoning default", stateStr))
			return
		}
		switch strings.ToLower(strings.TrimSpace(action.Arg)) {
		case "on", "true", "1", "aktif":
			v := true
			_ = d.store.SetReasoning(user, chat, thread, &v)
			replyPlain("💭 Reasoning live AKTIF di thread ini.")
		case "off", "false", "0", "nonaktif":
			v := false
			_ = d.store.SetReasoning(user, chat, thread, &v)
			replyPlain("Reasoning live NONAKTIF (hanya tampil tool calls).")
		case "default", "reset":
			_ = d.store.SetReasoning(user, chat, thread, nil)
			replyPlain("Reasoning live dikembalikan ke default.")
		default:
			replyPlain("Gunakan: /reasoning on | /reasoning off | /reasoning default")
		}

	case ActionUsage:
		if d.usage != nil {
			handled, txt, err := d.usage.Trigger(ctx, chat, thread, action.Arg)
			if err != nil {
				replyPlain(err.Error())
				return
			}
			if !handled && txt != "" {
				replyPlain(txt)
			}
			return
		}
		txt, err := RunUsage(ctx, d.cfg.AgyBinary, workDir)
		if err != nil {
			replyPlain(err.Error())
			return
		}
		replyPlain(txt)

	case ActionPrompt:
		if done := d.startPromptOrdered(ctx, key, workDir, user, chat, thread, msgID, action.Arg); done != nil {
			<-done
		}
	}

	if d.usage != nil && action.Kind != ActionUsage && action.Kind != ActionOff {
		d.usage.RecordActivityAndWake(chat, thread, false)
	}
}

func isStaleConversationErr(errText string) bool {
	low := strings.ToLower(errText)
	return strings.Contains(low, "not found") && strings.Contains(low, "conversation")
}

func (d *Dispatcher) startPromptOrdered(ctx context.Context, key, workDir, user, chat, thread, msgID, prompt string) <-chan struct{} {
	if strings.TrimSpace(prompt) == "" {
		_, _ = d.sender.SendMessage(ctx, chat, thread, "Prompt kosong.", false, true)
		return nil
	}
	d.recordUserReplyTS(chat, thread)
	if d.usage != nil {
		d.usage.RecordActivityAndWake(chat, thread, false)
	}

	gate := d.topicGate(key)
	gate.Lock()
	d.beginAcquiring(key)
	gateReleased := false
	releaseAcquireAndGate := func() {
		d.endAcquiring(key)
		if !gateReleased {
			gateReleased = true
			gate.Unlock()
		}
	}

	current, err := d.store.Current(user, chat, thread)
	if err != nil {
		releaseAcquireAndGate()
		_, _ = d.sender.SendMessage(ctx, chat, thread, "Indeks tidak tersedia.", false, true)
		return nil
	}
	desiredModel, _ := d.store.GetModel(user, chat, thread)

	sess, freshlySpawned, spawnStopped, err := d.acquireSessionLocked(key, workDir, user, chat, thread, desiredModel, current)
	if err != nil {
		releaseAcquireAndGate()
		if spawnStopped {
			return nil
		}
		_, _ = d.sender.SendMessage(ctx, chat, thread, redact.RedactSensitive(err.Error()), false, true)
		return nil
	}
	if err := d.store.StartJob(chat, msgID); err != nil {
		releaseAcquireAndGate()
		_, _ = d.sender.SendMessage(ctx, chat, thread, "Gagal mencatat pekerjaan; AGY tidak dijalankan.", false, true)
		return nil
	}

	seq := d.jobSeq.Add(1)
	handle, queued, err := sess.SendPrompt(prompt)
	if err != nil {
		d.dropSessionIfSame(key, sess)
		_ = d.store.FinishJob(chat, msgID, "failed")
		releaseAcquireAndGate()
		_, _ = d.sender.SendMessage(ctx, chat, thread, redact.RedactSensitive(err.Error()), false, true)
		return nil
	}
	if queued {
		log.Printf("turn queued_active key=%s sid=%s seq=%d", key, sess.ID(), seq)
	}

	d.mu.Lock()
	d.running[key] = runningEntry{pid: sess.PID, seq: seq}
	d.mu.Unlock()
	releaseAcquireAndGate()

	done := make(chan struct{})
	go func() {
		defer close(done)
		d.runTurnWithStaleRetry(ctx, key, workDir, user, chat, thread, msgID, prompt, desiredModel, current, sess, freshlySpawned, queued, seq, handle)
	}()
	return done
}

func (d *Dispatcher) runTurnWithStaleRetry(
	ctx context.Context,
	key, workDir, user, chat, thread, msgID, prompt, desiredModel, resumeID string,
	sess *streamcli.Session,
	freshlySpawned bool,
	queued bool,
	seq uint64,
	handle streamcli.TurnHandle,
) {
	outcome := d.waitTurn(ctx, key, user, chat, thread, msgID, sess, seq, handle, queued, !(freshlySpawned && resumeID != ""))
	if !outcome.retryFresh || !freshlySpawned || resumeID == "" || ctx.Err() != nil {
		return
	}

	log.Printf("stale conversation %s for %s; retrying with fresh session", resumeID, key)
	d.dropSessionIfSame(key, sess)
	_ = d.store.ClearCurrent(user, chat, thread)

	gate := d.topicGate(key)
	gate.Lock()
	d.beginAcquiring(key)
	freshSess, _, spawnStopped, err := d.acquireSessionLocked(key, workDir, user, chat, thread, desiredModel, "")
	if err != nil {
		d.endAcquiring(key)
		gate.Unlock()
		_ = d.store.FinishJob(chat, msgID, "failed")
		if !spawnStopped {
			_, _ = d.sender.SendMessage(ctx, chat, thread, redact.RedactSensitive(err.Error()), false, true)
		}
		return
	}
	seq2 := d.jobSeq.Add(1)
	handle2, _, err := freshSess.SendPrompt(prompt)
	if err != nil {
		d.dropSessionIfSame(key, freshSess)
		d.endAcquiring(key)
		gate.Unlock()
		_ = d.store.FinishJob(chat, msgID, "failed")
		_, _ = d.sender.SendMessage(ctx, chat, thread, redact.RedactSensitive(err.Error()), false, true)
		return
	}
	d.mu.Lock()
	d.running[key] = runningEntry{pid: freshSess.PID, seq: seq2}
	d.mu.Unlock()
	d.endAcquiring(key)
	gate.Unlock()

	_ = d.waitTurn(ctx, key, user, chat, thread, msgID, freshSess, seq2, handle2, false, true)
}

type turnOutcome struct {
	retryFresh bool
}

func (d *Dispatcher) waitTurn(ctx context.Context, key, user, chat, thread, msgID string, sess *streamcli.Session, seq uint64, handle streamcli.TurnHandle, queued, notifyErr bool) turnOutcome {
	turnStart := time.Now()
	defer d.removeRunningIfMatch(key, sess.PID, seq)

	bubble := telegram.NewProgressBubble(
		d.sender,
		chat,
		thread,
		d.cfg.ProgressEditInterval,
		d.cfg.ProgressCharLimit,
		d.cfg.TypingInterval,
	)
	showReason, _ := d.store.IsReasoningDefault(user, chat, thread, d.cfg.DefaultReasoning)
	bubble.SetShowReasoning(showReason)
	bubble.SetStopCallback("agy:stop")
	bubble.StartTyping(ctx)
	if queued {
		bubble.AddLine(ctx, "⏳ Mengantre giliran AGY...")
	}

	timer := time.NewTimer(d.cfg.TurnTimeout)
	defer timer.Stop()

	sawProgress := false
	var (
		finalResp  string
		finalCID   string
		gotDone    bool
		wasStopped bool
		timedOut   bool
		streamErr  string
	)

	progCh := handle.Progress
loop:
	for {
		select {
		case <-ctx.Done():
			streamErr = "Router dihentikan."
			break loop
		case <-timer.C:
			timedOut = true
			break loop
		case pmsg, ok := <-progCh:
			if !ok {
				progCh = nil
				continue
			}
			switch pmsg.Kind {
			case streamcli.TurnProgress:
				if pmsg.Text != "" {
					sawProgress = true
					bubble.AddLine(ctx, pmsg.Text)
				}
			case streamcli.TurnThinking:
				if pmsg.Text != "" && showReason {
					sawProgress = true
					if pmsg.IsDelta {
						bubble.UpdateThinking(ctx, pmsg.Text)
					} else {
						bubble.AddThinking(ctx, pmsg.Text)
					}
				}
			}
		case dmsg, ok := <-handle.Done:
			if !ok {
				streamErr = "Stream AGY terputus."
				break loop
			}
			finalCID = dmsg.ConversationID
			switch dmsg.Kind {
			case streamcli.TurnStopped:
				wasStopped = true
			case streamcli.TurnDone:
				finalResp = dmsg.Response
				gotDone = true
			case streamcli.TurnError:
				streamErr = dmsg.Err
			}
			break loop
		}
	}

	for {
		select {
		case pmsg, ok := <-handle.Progress:
			if !ok {
				goto drained
			}
			switch pmsg.Kind {
			case streamcli.TurnProgress:
				if pmsg.Text != "" {
					sawProgress = true
					bubble.AddLine(ctx, pmsg.Text)
				}
			case streamcli.TurnThinking:
				if pmsg.Text != "" && showReason {
					sawProgress = true
					if pmsg.IsDelta {
						bubble.UpdateThinking(ctx, pmsg.Text)
					} else {
						bubble.AddThinking(ctx, pmsg.Text)
					}
				}
			}
		default:
			goto drained
		}
	}
drained:

	flushCtx := ctx
	var flushCancel context.CancelFunc
	if ctx.Err() != nil {
		flushCtx, flushCancel = context.WithTimeout(context.Background(), 3*time.Second)
		defer flushCancel()
	}
	bubble.Finalize(flushCtx)

	if wasStopped {
		_ = d.store.FinishJob(chat, msgID, "stopped")
		log.Printf("turn outcome=stopped key=%s sid=%s elapsed=%s", key, sess.ID(), time.Since(turnStart).Round(time.Millisecond))
		if d.usage != nil {
			d.usage.RecordActivityAndWake(chat, thread, true)
		}
		return turnOutcome{}
	}

	if timedOut {
		d.dropSessionIfSame(key, sess)
		_ = d.store.FinishJob(chat, msgID, "failed")
		log.Printf("turn outcome=timeout key=%s sid=%s elapsed=%s", key, sess.ID(), time.Since(turnStart).Round(time.Millisecond))
		_, _ = d.sender.SendMessage(flushCtx, chat, thread, "AGY timeout setelah 30 menit. Tidak diulang otomatis.", false, true)
		if d.usage != nil {
			d.usage.RecordActivityAndWake(chat, thread, true)
		}
		return turnOutcome{}
	}

	if gotDone {
		if finalCID == "" {
			finalCID = sess.ID()
		}
		if finalCID != "" && d.isStreamCurrent(key, sess) {
			if err := d.store.Record(user, chat, thread, finalCID); err != nil {
				d.dropSessionIfSame(key, sess)
				_ = d.store.FinishJob(chat, msgID, "failed")
				log.Printf("turn outcome=index_error key=%s sid=%s err=%v", key, finalCID, err)
				_, _ = d.sender.SendMessage(flushCtx, chat, thread, "AGY selesai, tetapi indeks gagal disimpan.", false, true)
				return turnOutcome{}
			}
		}
		_ = d.store.FinishJob(chat, msgID, "completed")
		if !sess.IsAlive() {
			d.dropSessionIfSame(key, sess)
		}
		log.Printf("turn outcome=done key=%s sid=%s resp_bytes=%d elapsed=%s", key, finalCID, len(finalResp), time.Since(turnStart).Round(time.Millisecond))
		d.deliverResponse(flushCtx, chat, thread, finalResp)
		if d.usage != nil {
			d.usage.RecordActivityAndWake(chat, thread, true)
		}
		return turnOutcome{}
	}

	if ctx.Err() != nil {
		d.dropSessionIfSame(key, sess)
		_ = d.store.FinishJob(chat, msgID, "interrupted")
		log.Printf("turn outcome=interrupted key=%s sid=%s elapsed=%s", key, sess.ID(), time.Since(turnStart).Round(time.Millisecond))
		return turnOutcome{}
	}

	errDetail := streamErr
	if errDetail == "" {
		errDetail = sess.ErrTail()
	}
	if !notifyErr && !sawProgress && isStaleConversationErr(errDetail) {
		return turnOutcome{retryFresh: true}
	}

	d.dropSessionIfSame(key, sess)
	_ = d.store.FinishJob(chat, msgID, "failed")
	errMsg := streamErr
	if errMsg == "" {
		if tail := sess.ErrTail(); tail != "" {
			errMsg = fmt.Sprintf("AGY berhenti atau gagal (%s). Tidak diulang otomatis.", tail)
		} else {
			errMsg = "AGY berhenti, gagal, atau timeout. Tidak diulang otomatis."
		}
	}
	log.Printf("turn outcome=error key=%s elapsed=%s err=%q", key, time.Since(turnStart).Round(time.Millisecond), redact.RedactSensitive(errMsg))
	_, _ = d.sender.SendMessage(flushCtx, chat, thread, errMsg, false, true)
	if d.usage != nil {
		d.usage.RecordActivityAndWake(chat, thread, true)
	}
	return turnOutcome{}
}

func (d *Dispatcher) handleFallback(ctx context.Context, topicKey, chat, thread string, msg *telegram.Message) {
	if d.fallback == nil {
		_, _ = d.sender.SendMessage(ctx, chat, thread, "Mode sticky AGY sedang OFF (tanpa Hermes fallback). Kirim /agy on atau awali pesan dengan /agy <pesan>.", false, true)
		return
	}
	if msg.HasMedia() {
		_, _ = d.sender.SendMessage(ctx, chat, thread, "Mode /agy off (9Router) hanya mendukung teks. Gunakan /agy <pesan> atau /agy on untuk analisis gambar/file.", false, true)
		return
	}
	gate := d.topicGate(topicKey)
	gate.Lock()
	defer gate.Unlock()

	prompt, mediaErr := d.buildPromptText(ctx, msg, false, chat, strconv.FormatInt(msg.MessageID, 10), false)
	if mediaErr != nil && strings.TrimSpace(prompt) == "" {
		_, _ = d.sender.SendMessage(ctx, chat, thread, "Gagal mengunduh lampiran dari Telegram: "+mediaErr.Error(), false, true)
		return
	}
	if strings.TrimSpace(prompt) == "" {
		return
	}
	d.recordUserReplyTS(chat, thread)
	t0 := time.Now()
	bubble := telegram.NewProgressBubble(d.sender, chat, thread, d.cfg.ProgressEditInterval, d.cfg.ProgressCharLimit, d.cfg.TypingInterval)
	bubble.StartTyping(ctx)
	reply, err := d.fallback.Complete(ctx, topicKey, prompt)

	flushCtx := ctx
	var flushCancel context.CancelFunc
	if ctx.Err() != nil {
		flushCtx, flushCancel = context.WithTimeout(context.Background(), 3*time.Second)
		defer flushCancel()
	}
	bubble.Finalize(flushCtx)
	if err != nil {
		log.Printf("fallback status=error key=%s elapsed=%s err=%v", topicKey, time.Since(t0).Round(time.Millisecond), err)
		_, _ = d.sender.SendMessage(flushCtx, chat, thread, "Fallback 9Router gagal: "+err.Error(), false, true)
		return
	}
	log.Printf("fallback status=ok key=%s resp_bytes=%d elapsed=%s", topicKey, len(reply), time.Since(t0).Round(time.Millisecond))
	d.deliverResponse(flushCtx, chat, thread, reply)
}

func (d *Dispatcher) deliverResponse(ctx context.Context, chat, thread, rawText string) {
	cleaned, attachments := telegram.ExtractOutboundAttachmentsWithHome(rawText, d.cfg.CacheDir, d.cfg.HomeDir, d.cfg.MaxAttachBytes)
	if strings.TrimSpace(cleaned) == "" {
		if len(attachments) > 0 {
			cleaned = "📎 File terlampir."
		} else {
			cleaned = "(AGY tidak memberikan respons teks.)"
		}
	}
	if _, err := d.sender.SendMessage(ctx, chat, thread, cleaned, true, true); err != nil {
		log.Printf("send final message error (chat=%s thread=%s): %v", chat, thread, err)
	}
	for _, path := range attachments {
		if err := d.sender.SendDocument(ctx, chat, thread, path, filepath.Base(path), true); err != nil {
			log.Printf("send attachment %s failed: %v", filepath.Base(path), err)
			_, _ = d.sender.SendMessage(ctx, chat, thread, fmt.Sprintf("⚠️ Gagal mengirim lampiran %s: %v", filepath.Base(path), err), false, true)
		}
	}
}

func (d *Dispatcher) buildPromptText(ctx context.Context, msg *telegram.Message, explicit bool, chat, msgID string, includeMedia bool) (string, error) {
	var parts []string
	var dlErr error

	if hasExplicitReply(msg) {
		ref := strings.TrimSpace(msg.ReplyToMessage.Text)
		if ref == "" {
			ref = strings.TrimSpace(msg.ReplyToMessage.Caption)
		}
		if ref != "" {
			runes := []rune(ref)
			if len(runes) > 400 {
				ref = string(runes[:400]) + "…"
			}
			parts = append(parts, fmt.Sprintf("[Replying to: %s]", ref))
		}
		if includeMedia {
			for idx, media := range telegram.ExtractAllInboundMedia(msg.ReplyToMessage) {
				destDir := filepath.Join(d.cfg.CacheDir, "inbound")
				prefix := fmt.Sprintf("%s_reply_%d_%d", chat, msg.ReplyToMessage.MessageID, idx)
				if path, err := d.sender.DownloadMedia(ctx, media.FileID, destDir, prefix, media.FileName, d.cfg.MaxInboundBytes); err == nil {
					parts = append(parts, telegram.FormatInboundAttachmentLine(path, media.MimeType))
				}
			}
		}
	}

	raw := msg.Text
	if raw == "" {
		raw = msg.Caption
	}
	raw = telegram.StripBotMention(raw, d.cfg.BotUsername)
	if explicit {
		raw = telegram.StripAgyCommand(raw)
	}
	if trimmed := strings.TrimSpace(raw); trimmed != "" {
		parts = append(parts, trimmed)
	}

	if includeMedia {
		for idx, media := range telegram.ExtractAllInboundMedia(msg) {
			destDir := filepath.Join(d.cfg.CacheDir, "inbound")
			prefix := fmt.Sprintf("%s_%s", chat, msgID)
			if idx > 0 {
				prefix = fmt.Sprintf("%s_%s_%d", chat, msgID, idx)
			}
			if path, err := d.sender.DownloadMedia(ctx, media.FileID, destDir, prefix, media.FileName, d.cfg.MaxInboundBytes); err == nil {
				parts = append(parts, telegram.FormatInboundAttachmentLine(path, media.MimeType))
			} else {
				log.Printf("download inbound media failed: %v", err)
				dlErr = err
			}
		}
	}

	return strings.TrimSpace(strings.Join(parts, "\n\n")), dlErr
}

func (d *Dispatcher) acquireSessionLocked(key, workDir, user, chat, thread, desiredModel, current string) (*streamcli.Session, bool, bool, error) {
	if workDir == "" {
		workDir = d.cfg.HomeDir
	}
	d.mu.Lock()
	startStopGen := d.stopGen[key]
	existing := d.sessions[key]
	if existing != nil && existing.IsAlive() {
		if existing.HasActiveTurn() || (existing.Model() == desiredModel && existing.WorkDir() == workDir && (current == "" || current == existing.ID())) {
			existing.TouchActivity()
			d.mu.Unlock()
			return existing, false, false, nil
		}
		delete(d.sessions, key)
		d.mu.Unlock()
		existing.Kill()
	} else {
		if existing != nil {
			delete(d.sessions, key)
		}
		d.mu.Unlock()
		if existing != nil {
			existing.Kill()
		}
	}

	onConvID := func(cid string) {
		if cid != "" {
			_ = d.store.Record(user, chat, thread, cid)
		}
	}

	t0 := time.Now()
	created, err := streamcli.Start(d.cfg.AgyBinary, workDir, desiredModel, current, onConvID)
	if err != nil {
		log.Printf("streamcli start_failed key=%s model=%s resume=%v elapsed=%s err=%v", key, desiredModel, current != "", time.Since(t0).Round(time.Millisecond), redact.RedactSensitive(err.Error()))
		return nil, false, false, err
	}

	d.mu.Lock()
	stoppedByUser := d.stopGen[key] != startStopGen
	if !stoppedByUser {
		d.sessions[key] = created
	}
	d.mu.Unlock()

	if stoppedByUser {
		created.Kill()
		return nil, false, true, context.Canceled
	}
	log.Printf("streamcli start_ok key=%s model=%s resume=%v pid=%d elapsed=%s", key, desiredModel, current != "", created.PID, time.Since(t0).Round(time.Millisecond))
	return created, true, false, nil
}

func (d *Dispatcher) isStreamCurrent(key string, target *streamcli.Session) bool {
	d.mu.Lock()
	defer d.mu.Unlock()
	return d.sessions[key] == target
}

func (d *Dispatcher) beginAcquiring(key string) {
	d.mu.Lock()
	d.acquiring[key]++
	d.mu.Unlock()
}

func (d *Dispatcher) endAcquiring(key string) {
	d.mu.Lock()
	if d.acquiring[key] <= 1 {
		delete(d.acquiring, key)
	} else {
		d.acquiring[key]--
	}
	d.mu.Unlock()
}

func (d *Dispatcher) topicGate(key string) *sync.Mutex {
	d.mu.Lock()
	defer d.mu.Unlock()
	g, ok := d.gates[key]
	if !ok {
		g = &sync.Mutex{}
		d.gates[key] = g
	}
	return g
}

func (d *Dispatcher) isTopicBusy(key string) bool {
	d.mu.Lock()
	defer d.mu.Unlock()
	if _, ok := d.running[key]; ok {
		return true
	}
	if d.acquiring[key] > 0 {
		return true
	}
	if s, ok := d.sessions[key]; ok && s.HasActiveTurn() {
		return true
	}
	return false
}

func (d *Dispatcher) hasAnyActiveTurn() bool {
	d.mu.Lock()
	defer d.mu.Unlock()
	if len(d.running) > 0 || len(d.acquiring) > 0 {
		return true
	}
	for _, s := range d.sessions {
		if s != nil && s.IsAlive() && s.HasActiveTurn() {
			return true
		}
	}
	return false
}

func (d *Dispatcher) hasWarmSession(key string) bool {
	d.mu.Lock()
	defer d.mu.Unlock()
	s, ok := d.sessions[key]
	return ok && s.IsAlive()
}

func (d *Dispatcher) removeRunningIfMatch(key string, pid int, seq uint64) {
	d.mu.Lock()
	if cur, ok := d.running[key]; ok && cur.pid == pid && cur.seq == seq {
		delete(d.running, key)
	}
	d.mu.Unlock()
}

func (d *Dispatcher) stopTopic(key string) (bool, *streamcli.Session) {
	d.mu.Lock()
	_, wasRunning := d.running[key]
	delete(d.running, key)
	d.stopGen[key]++
	sess := d.sessions[key]
	delete(d.sessions, key)
	d.mu.Unlock()
	return wasRunning, sess
}

func (d *Dispatcher) dropSession(key string) {
	d.mu.Lock()
	sess := d.sessions[key]
	delete(d.sessions, key)
	d.mu.Unlock()
	if sess != nil {
		sess.Kill()
	}
}

func (d *Dispatcher) dropSessionIfSame(key string, target *streamcli.Session) {
	d.mu.Lock()
	var removed *streamcli.Session
	if d.sessions[key] == target {
		removed = target
		delete(d.sessions, key)
	}
	d.mu.Unlock()
	if removed != nil {
		removed.Kill()
	}
}

func (d *Dispatcher) formatSessionList(user, chat, thread string) string {
	sessions, err := d.store.Sessions(user, chat, thread)
	if err != nil {
		return "Gagal membaca indeks sesi."
	}
	if len(sessions) == 0 {
		return "Belum ada sesi AGY."
	}
	var lines []string
	for i, id := range sessions {
		lines = append(lines, fmt.Sprintf("%d. %s", i+1, id))
	}
	return strings.Join(lines, "\n")
}
