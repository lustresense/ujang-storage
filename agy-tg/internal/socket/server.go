package socket

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net"
	"os"
	"path/filepath"
	"runtime"
	"strconv"
	"strings"
	"sync"
	"time"

	"agy-tg/internal/config"
	"agy-tg/internal/redact"
	"agy-tg/internal/router"
	"agy-tg/internal/state"
	"agy-tg/internal/streamcli"
	"agy-tg/internal/telegram"
)

const (
	maxRequestBytes = 2 * 1024 * 1024 // 2 MiB max single socket request line
	readDeadline    = 5 * time.Second
)

// Request matches the JSON payload sent by `~/.hermes/plugins/agy-router/__init__.py`.
type Request struct {
	Platform string `json:"platform"`
	User     string `json:"user"`
	Chat     string `json:"chat"`
	Thread   string `json:"thread"`
	Message  string `json:"message"`
	Text     string `json:"text"`
	Explicit bool   `json:"explicit"`
}

// Response matches the NDJSON lines read by `~/.hermes/plugins/agy-router/__init__.py`.
type Response struct {
	Status string `json:"status"`
	Text   string `json:"text,omitempty"`
}

// Server serves local Unix socket requests from `hermes-gateway` (`plugins/agy-router`)
// and executes prompts via persistent non-ACP `agy --input-format stream-json --output-format stream-json`.
type Server struct {
	cfg   config.Config
	store *state.Store

	mu       sync.Mutex
	sessions map[string]*streamcli.Session
	gates    map[string]*sync.Mutex
	wg       sync.WaitGroup
	usage    *router.LiveUsageManager
}

// NewServer constructs a Unix socket AGY router server.
func NewServer(cfg config.Config, store *state.Store) *Server {
	var sender telegram.Sender
	if strings.TrimSpace(cfg.TelegramToken) != "" {
		sender = telegram.NewClient(cfg.TelegramToken, cfg.TelegramAPIBase)
	}
	srv := &Server{
		cfg:      cfg,
		store:    store,
		sessions: make(map[string]*streamcli.Session),
		gates:    make(map[string]*sync.Mutex),
		usage:    router.NewLiveUsageManager(cfg, store, sender),
	}
	srv.usage.SetBusyFn(srv.hasAnyActiveTurn)
	return srv
}

// Serve binds the Unix domain socket at cfg.SocketPath (mode 0600) and accepts
// connections until ctx is canceled.
func (s *Server) Serve(ctx context.Context) error {
	if runtime.GOOS == "windows" {
		return errors.New("agy-tg serve-socket hanya untuk mode plugin Hermes di Unix/Linux; gunakan 'agy-tg serve' di Windows")
	}
	sockPath := s.cfg.SocketPath
	if dir := filepath.Dir(sockPath); dir != "" && dir != "." {
		if err := os.MkdirAll(dir, 0o700); err != nil {
			return fmt.Errorf("create socket dir: %w", err)
		}
	}
	if err := os.Remove(sockPath); err != nil && !os.IsNotExist(err) {
		return fmt.Errorf("remove stale socket: %w", err)
	}

	ln, err := net.Listen("unix", sockPath)
	if err != nil {
		return fmt.Errorf("listen unix %s: %w", sockPath, err)
	}
	if err := os.Chmod(sockPath, 0o600); err != nil {
		_ = ln.Close()
		_ = os.Remove(sockPath)
		return fmt.Errorf("chmod socket 0600: %w", err)
	}

	defer func() {
		_ = ln.Close()
		_ = os.Remove(sockPath)
	}()

	s.startIdleReaper(ctx, s.cfg.SessionIdleTTL)
	s.wg.Add(1)
	go func() {
		defer s.wg.Done()
		s.usage.RunLoop(ctx)
	}()

	go func() {
		<-ctx.Done()
		_ = ln.Close()
		s.Shutdown()
	}()

	log.Printf("agy-tg serve-socket listening on %s (non-ACP stream-json, db=%s)", sockPath, s.cfg.DBPath)

	for {
		conn, err := ln.Accept()
		if err != nil {
			if ctx.Err() != nil || errors.Is(err, net.ErrClosed) {
				break
			}
			log.Printf("socket accept error: %v", err)
			continue
		}
		s.wg.Add(1)
		go func(c net.Conn) {
			defer s.wg.Done()
			s.handleConn(ctx, c)
		}(conn)
	}

	s.wg.Wait()
	return nil
}

// Shutdown terminates all warm `streamcli` child process groups cleanly.
func (s *Server) Shutdown() {
	s.mu.Lock()
	sessions := make([]*streamcli.Session, 0, len(s.sessions))
	for k, sess := range s.sessions {
		sessions = append(sessions, sess)
		delete(s.sessions, k)
	}
	s.mu.Unlock()

	for _, sess := range sessions {
		sess.Kill()
	}
}

// ReapIdleSessions closes warm non-ACP sessions idle longer than maxIdle.
func (s *Server) ReapIdleSessions(maxIdle time.Duration) int {
	if maxIdle <= 0 {
		return 0
	}
	s.mu.Lock()
	var victims []*streamcli.Session
	for k, sess := range s.sessions {
		if sess.HasActiveTurn() {
			continue
		}
		if !sess.IsAlive() || sess.IdleDuration() >= maxIdle {
			victims = append(victims, sess)
			delete(s.sessions, k)
		}
	}
	s.mu.Unlock()

	for _, sess := range victims {
		sess.Kill()
	}
	return len(victims)
}

func (s *Server) startIdleReaper(ctx context.Context, maxIdle time.Duration) {
	if maxIdle <= 0 {
		return
	}
	interval := time.Minute
	if maxIdle < interval {
		interval = maxIdle
	}
	lastHousekeep := time.Now()
	go func() {
		ticker := time.NewTicker(interval)
		defer ticker.Stop()
		for {
			select {
			case <-ctx.Done():
				return
			case <-ticker.C:
				if n := s.ReapIdleSessions(maxIdle); n > 0 {
					log.Printf("reaped %d idle AGY stream-json session(s)", n)
				}
				if time.Since(lastHousekeep) >= time.Hour {
					lastHousekeep = time.Now()
					if removed := router.CleanInboundCache(s.cfg.CacheDir, 7*24*time.Hour); removed > 0 {
						log.Printf("cleaned %d expired inbound cache file(s)", removed)
					}
					if s.store != nil {
						if pruned, err := s.store.PruneOldRows(10000); err == nil && pruned > 0 {
							log.Printf("pruned %d old state processed/job entries", pruned)
						}
					}
				}
			}
		}
	}()
}

func writeResponse(w io.Writer, resp Response) error {
	b, err := json.Marshal(resp)
	if err != nil {
		return err
	}
	b = append(b, '\n')
	_, err = w.Write(b)
	return err
}

func readBoundedRequestLine(r *bufio.Reader, maxBytes int) ([]byte, error) {
	var out []byte
	for {
		frag, err := r.ReadSlice('\n')
		if len(out)+len(frag) > maxBytes {
			return nil, errors.New("request line exceeds limit")
		}
		out = append(out, frag...)
		if err == nil {
			return bytes.TrimRight(out, "\r\n"), nil
		}
		if errors.Is(err, bufio.ErrBufferFull) {
			continue
		}
		if errors.Is(err, io.EOF) && len(out) > 0 {
			return bytes.TrimRight(out, "\r\n"), nil
		}
		return nil, err
	}
}

func (s *Server) handleConn(ctx context.Context, conn net.Conn) {
	defer conn.Close()

	if err := verifyPeerUID(conn); err != nil {
		log.Printf("socket peer rejected: %v", err)
		return
	}

	_ = conn.SetReadDeadline(time.Now().Add(readDeadline))
	line, err := readBoundedRequestLine(bufio.NewReaderSize(conn, 16*1024), maxRequestBytes)
	_ = conn.SetReadDeadline(time.Time{})
	if err != nil {
		_ = writeResponse(conn, Response{Status: "error", Text: "Request socket tidak valid."})
		return
	}

	var req Request
	if err := json.Unmarshal(line, &req); err != nil {
		_ = writeResponse(conn, Response{Status: "error", Text: "Payload JSON tidak valid."})
		return
	}

	if req.Platform != "telegram" || req.User != s.cfg.OwnerID {
		_ = writeResponse(conn, Response{Status: "error", Text: "Akses ditolak."})
		return
	}
	if _, ok := s.cfg.AllowedChats[req.Chat]; !ok {
		_ = writeResponse(conn, Response{Status: "error", Text: "Chat tidak diizinkan."})
		return
	}
	thread := strings.TrimSpace(req.Thread)
	if thread == "" {
		thread = "0"
	}
	project, ok := router.Classify(req.Chat, thread, s.cfg.AllowedChats)
	if !ok {
		_ = writeResponse(conn, Response{Status: "error", Text: "Topik tidak diizinkan."})
		return
	}

	msgID := strings.TrimSpace(req.Message)
	if msgID == "" {
		msgID = strconv.FormatInt(time.Now().UnixNano(), 10)
	}
	claimed, err := s.store.ClaimMessage(req.Chat, msgID)
	if err != nil {
		_ = writeResponse(conn, Response{Status: "error", Text: "Indeks tidak tersedia."})
		return
	}
	if !claimed {
		_ = writeResponse(conn, Response{Status: "duplicate"})
		return
	}

	topicKey := fmt.Sprintf("%s:%s:%s", req.User, req.Chat, thread)

	if req.Explicit {
		trimmed := strings.TrimSpace(req.Text)
		if strings.HasPrefix(trimmed, "[Attachment cached at:") || strings.HasPrefix(trimmed, "[Replying to:") {
			s.handlePrompt(ctx, conn, topicKey, req.User, req.Chat, thread, msgID, trimmed)
			return
		}
		action := router.ParseCommand(req.Text)
		if action.Kind != router.ActionPrompt {
			log.Printf("sock msg chat=%s thread=%s msg=%s project=%s action=%d", req.Chat, thread, msgID, project, action.Kind)
			s.handleAction(ctx, conn, action, project, topicKey, req.User, req.Chat, thread)
			return
		}
		s.handlePrompt(ctx, conn, topicKey, req.User, req.Chat, thread, msgID, action.Arg)
		return
	}

	s.handlePrompt(ctx, conn, topicKey, req.User, req.Chat, thread, msgID, strings.TrimSpace(req.Text))
}

func (s *Server) topicGate(key string) *sync.Mutex {
	s.mu.Lock()
	defer s.mu.Unlock()
	g, ok := s.gates[key]
	if !ok {
		g = &sync.Mutex{}
		s.gates[key] = g
	}
	return g
}

func (s *Server) getSession(key string) *streamcli.Session {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.sessions[key]
}

func (s *Server) dropSession(key string) {
	s.mu.Lock()
	sess := s.sessions[key]
	delete(s.sessions, key)
	s.mu.Unlock()
	if sess != nil {
		sess.Kill()
	}
}

func (s *Server) dropSessionIfSame(key string, target *streamcli.Session) {
	s.mu.Lock()
	if s.sessions[key] == target {
		delete(s.sessions, key)
	}
	s.mu.Unlock()
	if target != nil {
		target.Kill()
	}
}

func (s *Server) isTopicBusy(key string) bool {
	s.mu.Lock()
	sess := s.sessions[key]
	s.mu.Unlock()
	return sess != nil && sess.IsAlive() && sess.HasActiveTurn()
}

func (s *Server) hasAnyActiveTurn() bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	for _, sess := range s.sessions {
		if sess != nil && sess.IsAlive() && sess.HasActiveTurn() {
			return true
		}
	}
	return false
}

func (s *Server) formatSessionList(user, chat, thread string) string {
	sessions, err := s.store.Sessions(user, chat, thread)
	if err != nil || len(sessions) == 0 {
		return "Belum ada sesi AGY di topic ini."
	}
	cur, _ := s.store.Current(user, chat, thread)
	var b strings.Builder
	b.WriteString("Daftar sesi AGY:")
	for i, sid := range sessions {
		mark := ""
		if sid == cur {
			mark = " (aktif)"
		}
		fmt.Fprintf(&b, "\n%d. %s%s", i+1, sid, mark)
	}
	return b.String()
}

func (s *Server) handleAction(ctx context.Context, w io.Writer, action router.Action, project, key, user, chat, thread string) {
	replyDone := func(text string) {
		_ = writeResponse(w, Response{Status: "done", Text: text})
	}
	replyErr := func(text string) {
		_ = writeResponse(w, Response{Status: "error", Text: text})
	}

	switch action.Kind {
	case router.ActionHelp:
		replyDone(router.HelpText)

	case router.ActionOn:
		if err := s.store.SetEnabled(user, chat, thread, true); err != nil {
			replyErr("Gagal menyimpan mode topic.")
			return
		}
		replyDone("Mode sticky AGY AKTIF di topic ini. Chat biasa langsung masuk ke AGY; pakai /agy off untuk kembali ke Hermes.")

	case router.ActionOff:
		if err := s.store.SetEnabled(user, chat, thread, false); err != nil {
			replyErr("Gagal menyimpan mode topic.")
			return
		}
		replyDone("Mode sticky AGY NONAKTIF. Chat biasa kembali ke Hermes Ujang; pakai /agy <pesan> atau /agy on untuk AGY.")

	case router.ActionStatus:
		enabled, _ := s.store.IsEnabled(user, chat, thread)
		current, _ := s.store.Current(user, chat, thread)
		if current == "" {
			current = "(belum ada)"
		}
		model, _ := s.store.GetModel(user, chat, thread)
		if model == "" {
			model = "default"
		}
		sess := s.getSession(key)
		procState := "idle"
		if sess != nil && sess.IsAlive() {
			if sess.HasActiveTurn() {
				procState = "sedang berjalan"
			} else {
				procState = "idle (stream-json siap)"
			}
		}
		modeLabel := "OFF"
		if enabled {
			modeLabel = "ON"
		}
		replyDone(fmt.Sprintf(
			"Proyek/Topik: %s\nMode sticky: %s\nSesi aktif: %s\nModel: %s\nProses: %s",
			project, modeLabel, current, model, procState,
		))

	case router.ActionSessions:
		interrupted, _ := s.store.InterruptedCount()
		replyDone(fmt.Sprintf(
			"Proyek: %s\n%s\nPekerjaan terputus: %d (tidak dijalankan ulang).",
			project, s.formatSessionList(user, chat, thread), interrupted,
		))

	case router.ActionStop:
		s.mu.Lock()
		sess := s.sessions[key]
		delete(s.sessions, key)
		s.mu.Unlock()
		if sess != nil {
			wasBusy := sess.HasActiveTurn()
			sess.StopByUser()
			if wasBusy {
				replyDone("Sinyal stop dikirim.")
			} else {
				replyDone("Stream AGY dihentikan.")
			}
		} else {
			replyDone("Tidak ada proses AGY aktif.")
		}

	case router.ActionNew:
		gate := s.topicGate(key)
		if !gate.TryLock() {
			replyDone("AGY masih berjalan.")
			return
		}
		defer gate.Unlock()
		if s.isTopicBusy(key) {
			replyDone("AGY masih berjalan.")
			return
		}
		s.dropSession(key)
		if err := s.store.ClearCurrent(user, chat, thread); err != nil {
			replyErr("Gagal memperbarui indeks.")
			return
		}
		replyDone("Sesi berikutnya akan baru; sesi lama tetap tersimpan.")

	case router.ActionResume:
		gate := s.topicGate(key)
		if !gate.TryLock() {
			replyDone("AGY masih berjalan.")
			return
		}
		defer gate.Unlock()
		if s.isTopicBusy(key) {
			replyDone("AGY masih berjalan.")
			return
		}
		sessions, _ := s.store.Sessions(user, chat, thread)
		idx, err := strconv.Atoi(strings.TrimSpace(action.Arg))
		if err != nil || idx < 1 || idx > len(sessions) {
			replyDone(fmt.Sprintf("Pilih nomor sesi: /agy resume <nomor>\n%s", s.formatSessionList(user, chat, thread)))
			return
		}
		chosen := sessions[idx-1]
		if err := s.store.Resume(user, chat, thread, chosen); err != nil {
			replyDone(fmt.Sprintf("Pilih nomor sesi: /agy resume <nomor>\n%s", s.formatSessionList(user, chat, thread)))
			return
		}
		s.dropSession(key)
		replyDone(fmt.Sprintf("Sesi %s aktif.", chosen))

	case router.ActionModel:
		if !action.HasArg {
			cur, _ := s.store.GetModel(user, chat, thread)
			if cur == "" {
				cur = "default"
			}
			replyDone(fmt.Sprintf("Model AGY saat ini: %s", cur))
			return
		}
		if strings.EqualFold(strings.TrimSpace(action.Arg), "list") {
			txt, err := router.ListModels(ctx, s.cfg.AgyBinary, s.cfg.HomeDir)
			if err != nil {
				replyErr(err.Error())
				return
			}
			replyDone(txt)
			return
		}
		gate := s.topicGate(key)
		if !gate.TryLock() {
			replyDone("AGY masih berjalan.")
			return
		}
		defer gate.Unlock()
		if s.isTopicBusy(key) {
			replyDone("AGY masih berjalan.")
			return
		}
		resolved, isKnownAlias, err := router.ResolveModelWithMeta(action.Arg)
		if err != nil {
			replyErr(err.Error())
			return
		}
		if !isKnownAlias && resolved != nil {
			if err := router.ValidateRawModelAgainstCLI(ctx, s.cfg.AgyBinary, s.cfg.HomeDir, *resolved); err != nil {
				replyErr(err.Error())
				return
			}
		}
		s.dropSession(key)
		if err := s.store.SetModel(user, chat, thread, resolved); err != nil {
			replyErr("Gagal memperbarui model.")
			return
		}
		if resolved == nil {
			replyDone("Model AGY dikembalikan ke default.")
		} else {
			replyDone(fmt.Sprintf("Model AGY diset ke: %s", *resolved))
		}

	case router.ActionUsage:
		handled, txt, err := s.usage.Trigger(ctx, chat, thread, action.Arg)
		if err != nil {
			replyErr(err.Error())
			return
		}
		if handled {
			// Signal Python socket bridge cleanly without emitting a second message.
			_ = writeResponse(w, Response{Status: "steered"})
			return
		}
		replyDone(txt)
	}
	if action.Kind != router.ActionUsage && action.Kind != router.ActionOff {
		s.usage.RecordActivityAndWake(chat, thread, false)
	}
}

func (s *Server) recordUserReplyTS(chat, thread string) {
	nowTS := strconv.FormatInt(time.Now().Unix(), 10)
	_ = s.store.SetKV("last_user_msg_ts:"+chat+":"+thread, nowTS)
	_ = s.store.SetKV("last_user_msg_ts:"+chat, nowTS)
	_ = s.store.SetKV("last_user_msg_ts", nowTS)
}

func (s *Server) acquireSession(key, user, chat, thread, model, resumeID string) (*streamcli.Session, bool, error) {
	s.mu.Lock()
	existing := s.sessions[key]
	if existing != nil && existing.IsAlive() && existing.Model() == strings.TrimSpace(model) {
		s.mu.Unlock()
		return existing, false, nil
	}
	if existing != nil {
		delete(s.sessions, key)
	}
	s.mu.Unlock()

	if existing != nil {
		existing.Kill()
	}

	onConvID := func(cid string) {
		if cid != "" {
			_ = s.store.Record(user, chat, thread, cid)
		}
	}

	sess, err := streamcli.Start(s.cfg.AgyBinary, s.cfg.HomeDir, model, resumeID, onConvID)
	if err != nil {
		return nil, false, err
	}

	s.mu.Lock()
	s.sessions[key] = sess
	s.mu.Unlock()
	return sess, true, nil
}

func isStaleConversationErr(errText string) bool {
	low := strings.ToLower(errText)
	return strings.Contains(low, "not found") && strings.Contains(low, "conversation")
}

func (s *Server) handlePrompt(ctx context.Context, w io.Writer, key, user, chat, thread, msgID, prompt string) {
	if strings.TrimSpace(prompt) == "" {
		_ = writeResponse(w, Response{Status: "done", Text: "Prompt kosong."})
		return
	}
	s.recordUserReplyTS(chat, thread)
	s.usage.RecordActivityAndWake(chat, thread, false)

	if err := s.store.StartJob(chat, msgID); err != nil {
		_ = writeResponse(w, Response{Status: "error", Text: "Gagal mencatat pekerjaan; AGY tidak dijalankan."})
		return
	}

	_ = writeResponse(w, Response{Status: "started"})

	current, err := s.store.Current(user, chat, thread)
	if err != nil {
		_ = s.store.FinishJob(chat, msgID, "failed")
		_ = writeResponse(w, Response{Status: "error", Text: "Indeks tidak tersedia."})
		return
	}
	desiredModel, _ := s.store.GetModel(user, chat, thread)

	// Run up to 2 attempts: if resuming a stale conversation ID fails cleanly on startup
	// before emitting any tool progress, retry once with a fresh conversation.
	resumeID := current
	for attempt := 0; attempt < 2; attempt++ {
		gate := s.topicGate(key)
		gate.Lock()
		sess, freshlySpawned, err := s.acquireSession(key, user, chat, thread, desiredModel, resumeID)
		if err != nil {
			gate.Unlock()
			_ = s.store.FinishJob(chat, msgID, "failed")
			_ = writeResponse(w, Response{Status: "error", Text: redact.RedactSensitive(err.Error())})
			return
		}
		handle, queued, err := sess.SendPrompt(prompt)
		gate.Unlock()
		if err != nil {
			s.dropSessionIfSame(key, sess)
			_ = s.store.FinishJob(chat, msgID, "failed")
			_ = writeResponse(w, Response{Status: "error", Text: redact.RedactSensitive(err.Error())})
			return
		}
		if queued {
			_ = writeResponse(w, Response{Status: "progress", Text: "⏳ Mengantre giliran AGY..."})
		}

		outcome := s.streamTurn(ctx, w, key, user, chat, thread, msgID, sess, handle)
		if outcome.retryFresh && attempt == 0 && freshlySpawned && resumeID != "" {
			log.Printf("stale conversation %s for %s; retrying with fresh session", resumeID, key)
			s.dropSessionIfSame(key, sess)
			_ = s.store.ClearCurrent(user, chat, thread)
			resumeID = ""
			continue
		}
		return
	}
}

type turnOutcome struct {
	retryFresh bool
}

func (s *Server) streamTurn(ctx context.Context, w io.Writer, key, user, chat, thread, msgID string, sess *streamcli.Session, handle streamcli.TurnHandle) turnOutcome {
	turnStart := time.Now()
	timer := time.NewTimer(s.cfg.TurnTimeout)
	defer timer.Stop()

	sawProgress := false
	progCh := handle.Progress

	var (
		finalResp  string
		finalCID   string
		gotDone    bool
		wasStopped bool
		timedOut   bool
		streamErr  string
	)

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
			if pmsg.Kind == streamcli.TurnProgress && pmsg.Text != "" {
				sawProgress = true
				_ = writeResponse(w, Response{Status: "progress", Text: pmsg.Text})
			}
		case dmsg, ok := <-handle.Done:
			if !ok {
				streamErr = "Stream AGY terputus."
				break loop
			}
			finalCID = dmsg.ConversationID
			switch dmsg.Kind {
			case streamcli.TurnDone:
				finalResp = dmsg.Response
				gotDone = true
			case streamcli.TurnStopped:
				wasStopped = true
			case streamcli.TurnError:
				streamErr = dmsg.Err
			}
			break loop
		}
	}

	// Drain any buffered progress lines emitted right before Done/Error.
	for {
		select {
		case pmsg, ok := <-handle.Progress:
			if !ok {
				goto drained
			}
			if pmsg.Kind == streamcli.TurnProgress && pmsg.Text != "" {
				sawProgress = true
				_ = writeResponse(w, Response{Status: "progress", Text: pmsg.Text})
			}
		default:
			goto drained
		}
	}
drained:

	if wasStopped {
		_ = s.store.FinishJob(chat, msgID, "stopped")
		log.Printf("sock turn outcome=stopped key=%s elapsed=%s", key, time.Since(turnStart).Round(time.Millisecond))
		_ = writeResponse(w, Response{Status: "steered"})
		s.usage.RecordActivityAndWake(chat, thread, true)
		return turnOutcome{}
	}

	if timedOut {
		s.dropSessionIfSame(key, sess)
		_ = s.store.FinishJob(chat, msgID, "failed")
		log.Printf("sock turn outcome=timeout key=%s elapsed=%s", key, time.Since(turnStart).Round(time.Millisecond))
		_ = writeResponse(w, Response{Status: "error", Text: "AGY timeout setelah 30 menit. Tidak diulang otomatis."})
		s.usage.RecordActivityAndWake(chat, thread, true)
		return turnOutcome{}
	}

	if gotDone {
		if finalCID == "" {
			finalCID = sess.ID()
		}
		if finalCID != "" {
			_ = s.store.Record(user, chat, thread, finalCID)
		}
		_ = s.store.FinishJob(chat, msgID, "completed")
		if !sess.IsAlive() {
			s.dropSessionIfSame(key, sess)
		}
		log.Printf("sock turn outcome=done key=%s sid=%s resp_bytes=%d elapsed=%s", key, finalCID, len(finalResp), time.Since(turnStart).Round(time.Millisecond))
		_ = writeResponse(w, Response{Status: "done", Text: finalResp})
		s.usage.RecordActivityAndWake(chat, thread, true)
		return turnOutcome{}
	}

	if ctx.Err() != nil {
		s.dropSessionIfSame(key, sess)
		_ = s.store.FinishJob(chat, msgID, "interrupted")
		log.Printf("sock turn outcome=interrupted key=%s elapsed=%s", key, time.Since(turnStart).Round(time.Millisecond))
		_ = writeResponse(w, Response{Status: "steered"})
		return turnOutcome{}
	}

	errDetail := streamErr
	if errDetail == "" {
		errDetail = sess.ErrTail()
	}
	if !sawProgress && isStaleConversationErr(errDetail) {
		return turnOutcome{retryFresh: true}
	}

	s.dropSessionIfSame(key, sess)
	_ = s.store.FinishJob(chat, msgID, "failed")
	errMsg := streamErr
	if errMsg == "" {
		if tail := sess.ErrTail(); tail != "" {
			errMsg = fmt.Sprintf("AGY berhenti atau gagal (%s). Tidak diulang otomatis.", tail)
		} else {
			errMsg = "AGY berhenti, gagal, atau timeout. Tidak diulang otomatis."
		}
	}
	log.Printf("sock turn outcome=error key=%s elapsed=%s err=%q", key, time.Since(turnStart).Round(time.Millisecond), redact.RedactSensitive(errMsg))
	_ = writeResponse(w, Response{Status: "error", Text: errMsg})
	s.usage.RecordActivityAndWake(chat, thread, true)
	return turnOutcome{}
}
