package router

import (
	"context"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"

	"agy-tg/internal/config"
	"agy-tg/internal/fallback"
	"agy-tg/internal/state"
	"agy-tg/internal/telegram"
)

func TestClassifyModelsAndCommands(t *testing.T) {
	if p, ok := Classify("-1004325835124", "2", nil); !ok || p != "sketchbook-universe" {
		t.Fatalf("Classify topic 2 = (%q, %v)", p, ok)
	}
	if p, ok := Classify("-1004421355449", "1", nil); !ok || p != "ujang-daily" {
		t.Fatalf("Classify ujang-daily = (%q, %v)", p, ok)
	}
	if p, ok := Classify("-1009999", "0", map[string]struct{}{"-1009999": {}}); !ok || p != "custom-chat" {
		t.Fatalf("Classify custom allowlisted chat = (%q, %v)", p, ok)
	}
	if _, ok := Classify("-999", "2", nil); ok {
		t.Fatal("unknown chat should not classify")
	}

	cases := map[string]string{
		"hydrogen high":     "gemini-4-hydrogen-high",
		"hidrogen xhigh":    "gemini-4-hydrogen-xhigh",
		"low":               "gemini-4-hydrogen-low",
		"hydrogen med":      "gemini-4-hydrogen-medium",
		"neon high":         "gemini-4-neon-high",
		"neon":              "gemini-4-neon-high",
		"neon xhigh":        "gemini-4-neon-xhigh",
		"carbon high":       "gemini-4-carbon-high",
		"karbon med":        "gemini-4-carbon-medium",
		"opus high":         "claude-opus-5-5-high",
		"claude opus low":   "claude-opus-5-5-low",
		"sonnet":            "claude-sonnet-5-5-high",
		"orchestrator neon": "gemini-pro-orchestrator-neon",
	}
	for in, want := range cases {
		got, err := ResolveModelAlias(in)
		if err != nil || got == nil || *got != want {
			t.Fatalf("ResolveModelAlias(%q) = (%v, %v), want %q", in, got, err, want)
		}
	}
	if got, err := ResolveModelAlias("default"); err != nil || got != nil {
		t.Fatalf("ResolveModelAlias(default) = (%v, %v)", got, err)
	}
	if _, err := ResolveModelAlias("bad spaced model"); err == nil {
		t.Fatal("expected error for invalid spaced model")
	}
	if _, err := ResolveModelAlias("-flag-injection"); err == nil {
		t.Fatal("expected error for leading dash model name")
	}

	if ParseCommand("on").Kind != ActionOn || ParseCommand("On").Kind != ActionOn ||
		ParseCommand("Stop").Kind != ActionStop || ParseCommand("Resume 2").Arg != "2" ||
		ParseCommand("Resume\t3").Arg != "3" || ParseCommand("Model\nneon high").Arg != "neon high" ||
		ParseCommand("Model High").Arg != "High" || ParseCommand("usage off").Kind != ActionUsage ||
		ParseCommand("usage off").Arg != "off" || ParseCommand("Usage").Kind != ActionUsage {
		t.Fatal("ParseCommand mismatch")
	}
	if _, ok := isTelegramSlashCommand("/home/agentops/file.md baca ini"); ok {
		t.Fatal("filesystem path must NOT be treated as Telegram slash command")
	}
	if cmd, ok := isTelegramSlashCommand("/plan@agentsensebot rev"); !ok || cmd != "/plan" {
		t.Fatalf("expected /plan slash command, got (%q, %v)", cmd, ok)
	}
}

type recordSender struct {
	mu         sync.Mutex
	msgs       []string
	edits      []string
	markups    []any
	answers    []string
	docs       []string
	inbound    string
	inboundErr error
}

func (r *recordSender) SendMessage(_ context.Context, _, _, text string, _, _ bool) (int64, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.msgs = append(r.msgs, text)
	return int64(len(r.msgs)), nil
}
func (r *recordSender) SendMessageWithMarkup(ctx context.Context, chatID, threadID, text string, htmlMode, notify bool, replyMarkup any) (int64, error) {
	r.mu.Lock()
	r.markups = append(r.markups, replyMarkup)
	r.mu.Unlock()
	return r.SendMessage(ctx, chatID, threadID, text, htmlMode, notify)
}
func (r *recordSender) EditMessage(_ context.Context, _ string, _ int64, text string, _ bool) error {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.edits = append(r.edits, text)
	return nil
}
func (r *recordSender) EditMessageWithMarkup(ctx context.Context, chatID string, messageID int64, text string, htmlMode bool, replyMarkup any) error {
	r.mu.Lock()
	r.markups = append(r.markups, replyMarkup)
	r.mu.Unlock()
	return r.EditMessage(ctx, chatID, messageID, text, htmlMode)
}
func (r *recordSender) EditMessageRaw(_ context.Context, _ string, _ int64, _ string, _ string, _ any) error {
	return nil
}
func (r *recordSender) AnswerCallbackQuery(_ context.Context, _, text string, _ bool) error {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.answers = append(r.answers, text)
	return nil
}
func (r *recordSender) SendTyping(_ context.Context, _, _ string) error { return nil }
func (r *recordSender) SendDocument(_ context.Context, _, _, filePath, _ string, _ bool) error {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.docs = append(r.docs, filePath)
	return nil
}
func (r *recordSender) DownloadMedia(_ context.Context, _, _, _, _ string, _ int64) (string, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	if r.inboundErr != nil {
		return "", r.inboundErr
	}
	return r.inbound, nil
}
func (r *recordSender) lastMsg() string {
	r.mu.Lock()
	defer r.mu.Unlock()
	if len(r.msgs) == 0 {
		return ""
	}
	return r.msgs[len(r.msgs)-1]
}
func (r *recordSender) allMsgs() []string {
	r.mu.Lock()
	defer r.mu.Unlock()
	return append([]string(nil), r.msgs...)
}

func writeFakeAgyBinary(t *testing.T, cacheZip string) string {
	t.Helper()
	script := `#!/usr/bin/env python3
import json, sys, time

args = sys.argv[1:]
if "acp" in args:
    sys.stderr.write("FORBIDDEN ACP INVOKED\n")
    sys.exit(99)

if len(args) >= 2 and args[0] == "-p" and args[1] == "/usage":
    print(json.dumps({"response": "QUOTA_OK 99%"}))
    sys.exit(0)

resume_id = ""
for i, a in enumerate(args):
    if a == "--conversation" and i + 1 < len(args):
        resume_id = args[i + 1]

if resume_id == "stale-conv-id":
    sys.stderr.write('conversation "stale-conv-id" not found\n')
    print(json.dumps({"event":"result","result":{"status":"ERROR","error":'conversation "stale-conv-id" not found'}}), flush=True)
    sys.exit(1)

conv_id = resume_id or "sid-e2e"
turn = 0
for raw in sys.stdin:
    raw = raw.strip()
    if not raw:
        continue
    msg = json.loads(raw)
    txt = msg.get("message", {}).get("content", "")
    turn += 1
    if turn == 1:
        print(json.dumps({"event":"init","conversation_id":conv_id}), flush=True)
    if txt == "SLOW":
        print(json.dumps({"event":"step_update","step_update":{"conversation_id":conv_id,"step_index":1,"state":"ACTIVE","step_type":"tool","tool_name":"run_command","tool_info":{"name":"run_command","parameters":{"toolSummary":"Working"}}}}), flush=True)
        time.sleep(0.35)
        print(json.dumps({"event":"result","result":{"conversation_id":conv_id,"status":"SUCCESS","response":"SLOW_DONE"}}), flush=True)
    elif txt == "HANG":
        print(json.dumps({"event":"step_update","step_update":{"conversation_id":conv_id,"step_index":2,"state":"ACTIVE","step_type":"tool","tool_name":"run_command","tool_info":{"name":"run_command","parameters":{"toolSummary":"Hanging"}}}}), flush=True)
        time.sleep(30)
    elif txt == "CRASH":
        sys.stderr.write("FATAL_STREAM_CRASH_DIAG\n")
        sys.stderr.flush()
        sys.exit(2)
    elif txt == "SEND_ZIP":
        out = "MEDIA:` + cacheZip + `\nZip siap."
        print(json.dumps({"event":"result","result":{"conversation_id":conv_id,"status":"SUCCESS","response":out}}), flush=True)
    else:
        print(json.dumps({"event":"step_update","step_update":{"conversation_id":conv_id,"step_index":3,"state":"ACTIVE","step_type":"tool","tool_name":"read_file","tool_info":{"name":"read_file","parameters":{"Path":"/tmp/x"}}}}), flush=True)
        print(json.dumps({"event":"result","result":{"conversation_id":conv_id,"status":"SUCCESS","response":"AGY:" + txt}}), flush=True)
`
	path := filepath.Join(t.TempDir(), "fake-agy-e2e")
	if err := os.WriteFile(path, []byte(script), 0o755); err != nil {
		t.Fatal(err)
	}
	return path
}

func TestDispatcherEndToEndAllFeatures(t *testing.T) {
	tmp := t.TempDir()
	cacheDir := filepath.Join(tmp, "cache")
	_ = os.MkdirAll(cacheDir, 0o700)
	zipFile := filepath.Join(cacheDir, "out.zip")
	_ = os.WriteFile(zipFile, []byte("PK\x03\x04"), 0o600)
	inboundImg := filepath.Join(cacheDir, "in.jpg")
	_ = os.WriteFile(inboundImg, []byte("JPG"), 0o600)

	// Mock 9Router for /agy off
	fbSrv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"choices":[{"message":{"content":"NINEROUTER_OK"}}]}`))
	}))
	defer fbSrv.Close()

	cfg := config.Config{
		HomeDir:              tmp,
		HermesDir:            tmp,
		CacheDir:             cacheDir,
		AgyBinary:            writeFakeAgyBinary(t, zipFile),
		BotUsername:          "agentsensebot",
		OwnerID:              "931592129",
		AllowedChats:         map[string]struct{}{"-1004325835124": {}, "-1004421355449": {}},
		TurnTimeout:          10 * time.Second,
		ProgressEditInterval: 20 * time.Millisecond,
		ProgressCharLimit:    3500,
		TypingInterval:       500 * time.Millisecond,
		MaxAttachBytes:       50 * 1024 * 1024,
		MaxInboundBytes:      20 * 1024 * 1024,
	}

	st, err := state.Open(filepath.Join(tmp, "state.json"))
	if err != nil {
		t.Fatal(err)
	}
	defer st.Close()

	sender := &recordSender{inbound: inboundImg}
	fb := fallback.NewClient("ninerouter", fbSrv.URL, "advisor-or-reviewer", "k", tmp)
	disp := NewDispatcher(cfg, st, sender, fb)
	defer disp.Shutdown()

	ctx := context.Background()
	nextID := int64(100)
	mkMsg := func(chat, thread int64, isForum bool, text string) *telegram.Message {
		nextID++
		return &telegram.Message{
			MessageID:       nextID,
			MessageThreadID: thread,
			From:            &telegram.User{ID: 931592129},
			Chat:            telegram.Chat{ID: chat, IsForum: isForum},
			Text:            text,
		}
	}

	// 1. /agy on in Topic 2
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "/agy on"))
	if !strings.Contains(sender.lastMsg(), "AKTIF") {
		t.Fatalf("expected /agy on confirmation, got %q", sender.lastMsg())
	}

	// 2. Plain sticky message + reply context + inbound photo
	mPhoto := mkMsg(-1004325835124, 2, true, "")
	mPhoto.Caption = "cek foto ini"
	mPhoto.Photo = []telegram.PhotoSize{{FileID: "p1"}}
	mPhoto.ReplyToMessage = &telegram.Message{MessageID: 999, Text: "konteks sebelumnya"}
	disp.HandleMessage(ctx, mPhoto)
	if !strings.Contains(sender.lastMsg(), "AGY:") || !strings.Contains(sender.lastMsg(), "konteks sebelumnya") || !strings.Contains(sender.lastMsg(), inboundImg) {
		t.Fatalf("sticky media+reply prompt mismatch: %q", sender.lastMsg())
	}

	// 2.5 Regression: Telegram implicit forum topic root (ReplyToMessage.MessageID == MessageThreadID) must NOT inject [Replying to:]
	mForumRoot := mkMsg(-1004325835124, 2, true, "pesan biasa di topic")
	mForumRoot.ReplyToMessage = &telegram.Message{MessageID: 2, Text: "topic root stub"}
	disp.HandleMessage(ctx, mForumRoot)
	if strings.Contains(sender.lastMsg(), "topic root stub") {
		t.Fatalf("forum topic root stub should not be injected as reply: %q", sender.lastMsg())
	}

	// 3. Outbound MEDIA: attachment delivery
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "SEND_ZIP"))
	if !strings.Contains(sender.lastMsg(), "Zip siap.") || len(sender.docs) != 1 || sender.docs[0] != zipFile {
		t.Fatalf("MEDIA attachment delivery failed: msg=%q docs=%v", sender.lastMsg(), sender.docs)
	}

	// 4. Mid-turn FIFO queueing (non-ACP stream-json)
	slowMsg := mkMsg(-1004325835124, 2, true, "SLOW")
	followMsg := mkMsg(-1004325835124, 2, true, "FOLLOWUP")
	var wg sync.WaitGroup
	wg.Add(2)
	go func() {
		defer wg.Done()
		disp.HandleMessage(ctx, slowMsg)
	}()
	time.Sleep(120 * time.Millisecond)
	go func() {
		defer wg.Done()
		disp.HandleMessage(ctx, followMsg)
	}()
	wg.Wait()
	allAfterQueue := strings.Join(sender.allMsgs(), "\n")
	if !strings.Contains(allAfterQueue, "SLOW_DONE") || !strings.Contains(allAfterQueue, "AGY:FOLLOWUP") || !strings.Contains(allAfterQueue, "Mengantre giliran AGY") {
		t.Fatalf("mid-turn FIFO queue failed, msgs=%v", sender.allMsgs())
	}

	// 5. Status, Sessions, Help, Model, Usage, New, Resume, Stop
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "/agy help"))
	if !strings.Contains(sender.lastMsg(), "Perintah AGY:") {
		t.Fatalf("help failed: %q", sender.lastMsg())
	}
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "/agy sessions"))
	if !strings.Contains(sender.lastMsg(), "1. sid-e2e") {
		t.Fatalf("sessions list failed: %q", sender.lastMsg())
	}
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "/agy status"))
	if !strings.Contains(sender.lastMsg(), "sid-e2e") || !strings.Contains(sender.lastMsg(), "stream-json siap") || strings.Contains(strings.ToUpper(sender.lastMsg()), "ACP") {
		t.Fatalf("status missing stream-json session or leaked ACP: %q", sender.lastMsg())
	}
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "/agy model"))
	if !strings.Contains(sender.lastMsg(), "default") {
		t.Fatalf("model query failed: %q", sender.lastMsg())
	}
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "/agy model hydrogen high"))
	if !strings.Contains(sender.lastMsg(), "gemini-4-hydrogen-high") {
		t.Fatalf("model set failed: %q", sender.lastMsg())
	}
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "/agy model default"))
	if !strings.Contains(sender.lastMsg(), "dikembalikan ke default") {
		t.Fatalf("model reset failed: %q", sender.lastMsg())
	}
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "/agy usage"))
	if !strings.Contains(sender.lastMsg(), "QUOTA_OK 99%") {
		t.Fatalf("usage failed: %q", sender.lastMsg())
	}
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "/agy resume 99"))
	if !strings.Contains(sender.lastMsg(), "Pilih nomor sesi") {
		t.Fatalf("invalid resume should show list: %q", sender.lastMsg())
	}
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "/agy new"))
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "/agy resume 1"))
	if !strings.Contains(sender.lastMsg(), "sid-e2e aktif") {
		t.Fatalf("resume failed: %q", sender.lastMsg())
	}
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "/agy stop"))

	// 5.2 Regression: stream-json crash mid-turn reports error, drops dead session, and next turn auto-respawns cleanly
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "CRASH"))
	if !strings.Contains(sender.lastMsg(), "terputus") && !strings.Contains(sender.lastMsg(), "FATAL_STREAM_CRASH_DIAG") {
		t.Fatalf("crash error mismatch: %q", sender.lastMsg())
	}
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "AFTER_CRASH"))
	if !strings.Contains(sender.lastMsg(), "AGY:AFTER_CRASH") {
		t.Fatalf("auto-respawn after crash failed: %q", sender.lastMsg())
	}

	// 5.22 Regression: stale conversation ID auto-retries once with fresh session
	if err := st.Record("931592129", "-1004325835124", "2", "stale-conv-id"); err != nil {
		t.Fatal(err)
	}
	disp.dropSession("931592129:-1004325835124:2")
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "RECOVER_STALE"))
	if !strings.Contains(sender.lastMsg(), "AGY:RECOVER_STALE") {
		t.Fatalf("stale conversation fresh retry failed: %q", sender.lastMsg())
	}

	// 5.25 Regression: Idle stream-json session reaper frees RAM and next prompt seamlessly resumes
	time.Sleep(25 * time.Millisecond)
	if reaped := disp.ReapIdleSessions(10 * time.Millisecond); reaped != 1 {
		t.Fatalf("expected 1 reaped idle session, got %d", reaped)
	}
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "AFTER_REAP"))
	if !strings.Contains(sender.lastMsg(), "AGY:AFTER_REAP") {
		t.Fatalf("resume after idle reap failed: %q", sender.lastMsg())
	}

	// 5.3 Regression: captionless media download failure reports clear download error
	sender.mu.Lock()
	sender.inboundErr = os.ErrPermission
	sender.mu.Unlock()
	mFailMedia := mkMsg(-1004325835124, 2, true, "")
	mFailMedia.Photo = []telegram.PhotoSize{{FileID: "bad"}}
	disp.HandleMessage(ctx, mFailMedia)
	if !strings.Contains(sender.lastMsg(), "Gagal mengunduh lampiran") {
		t.Fatalf("expected media download error, got %q", sender.lastMsg())
	}
	sender.mu.Lock()
	sender.inboundErr = nil
	sender.mu.Unlock()

	// 5.5 Regression: /agy new/model rejected while busy + /agy stop mid-turn must NOT emit spurious disconnect error
	stopSlowMsg := mkMsg(-1004325835124, 2, true, "HANG")
	busyNewMsg := mkMsg(-1004325835124, 2, true, "/agy new")
	stopCmdMsg := mkMsg(-1004325835124, 2, true, "/agy stop")
	beforeStop := len(sender.allMsgs())
	var wgStop sync.WaitGroup
	wgStop.Add(1)
	go func() {
		defer wgStop.Done()
		disp.HandleMessage(ctx, stopSlowMsg)
	}()
	time.Sleep(150 * time.Millisecond)
	disp.HandleMessage(ctx, busyNewMsg)
	if !strings.Contains(sender.lastMsg(), "AGY masih berjalan") {
		t.Fatalf("expected busy rejection on /agy new, got %q", sender.lastMsg())
	}
	disp.HandleMessage(ctx, stopCmdMsg)
	wgStop.Wait()
	afterStop := sender.allMsgs()[beforeStop:]
	for _, m := range afterStop {
		if strings.Contains(m, "terputus") {
			t.Fatalf("/agy stop leaked spurious disconnect error: %v", afterStop)
		}
	}

	// 6. /agy off -> plain chat goes to 9Router fallback
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "/agy off"))
	disp.HandleMessage(ctx, mkMsg(-1004325835124, 2, true, "halo fallback"))
	if sender.lastMsg() != "NINEROUTER_OK" {
		t.Fatalf("expected 9Router fallback reply, got %q", sender.lastMsg())
	}

	// 7. Forum General topic (thread=0, isForum=true -> "1")
	disp.HandleMessage(ctx, mkMsg(-1004421355449, 0, true, "/agy on"))
	if !strings.Contains(sender.lastMsg(), "AKTIF") {
		t.Fatalf("forum General /agy on failed: %q", sender.lastMsg())
	}

	// 8. Duplicate message ignored
	beforeCount := len(sender.allMsgs())
	dup := &telegram.Message{
		MessageID:       nextID, // already claimed above
		MessageThreadID: 0,
		From:            &telegram.User{ID: 931592129},
		Chat:            telegram.Chat{ID: -1004421355449, IsForum: true},
		Text:            "/agy help",
	}
	disp.HandleMessage(ctx, dup)
	if len(sender.allMsgs()) != beforeCount {
		t.Fatal("duplicate message was processed twice")
	}
}

func TestDispatcherPhase1ConcurrencyAndReplySubcommands(t *testing.T) {
	// P0-3: Replying to another message with /agy stop|status|model must execute control command, never steer/prompt
	tmp := t.TempDir()
	cacheDir := filepath.Join(tmp, "cache")
	_ = os.MkdirAll(cacheDir, 0o700)
	zipFile := filepath.Join(cacheDir, "out.zip")
	_ = os.WriteFile(zipFile, []byte("PK"), 0o600)

	cfg := config.Config{
		HomeDir:              tmp,
		HermesDir:            tmp,
		CacheDir:             cacheDir,
		AgyBinary:            writeFakeAgyBinary(t, zipFile),
		BotUsername:          "agentsensebot",
		OwnerID:              "931592129",
		AllowedChats:         map[string]struct{}{"-1004325835124": {}},
		TurnTimeout:          10 * time.Second,
		ProgressEditInterval: 20 * time.Millisecond,
		ProgressCharLimit:    3500,
		TypingInterval:       500 * time.Millisecond,
		MaxAttachBytes:       50 * 1024 * 1024,
		MaxInboundBytes:      20 * 1024 * 1024,
	}
	st, err := state.Open(filepath.Join(tmp, "state.json"))
	if err != nil {
		t.Fatal(err)
	}
	defer st.Close()

	sender := &recordSender{}
	disp := NewDispatcher(cfg, st, sender, nil)
	defer disp.Shutdown()

	ctx := context.Background()
	replyTarget := &telegram.Message{MessageID: 888, Text: "pesan lama yang di-reply"}

	disp.HandleMessage(ctx, &telegram.Message{
		MessageID: 1001, MessageThreadID: 2,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -1004325835124, IsForum: true},
		ReplyToMessage: replyTarget,
		Text: "/agy status",
	})
	if !strings.Contains(sender.lastMsg(), "Proyek/Topik:") {
		t.Fatalf("reply + /agy status leaked as prompt: %q", sender.lastMsg())
	}

	disp.HandleMessage(ctx, &telegram.Message{
		MessageID: 1002, MessageThreadID: 2,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -1004325835124, IsForum: true},
		ReplyToMessage: replyTarget,
		Text: "/agy model neon",
	})
	if !strings.Contains(sender.lastMsg(), "gemini-4-neon-high") {
		t.Fatalf("reply + /agy model neon leaked as prompt: %q", sender.lastMsg())
	}

	// Start SLOW turn, then reply + /agy stop must stop it cleanly (not steer with "stop")
	var wg sync.WaitGroup
	wg.Add(1)
	go func() {
		defer wg.Done()
		disp.HandleMessage(ctx, &telegram.Message{
			MessageID: 1003, MessageThreadID: 2,
			From: &telegram.User{ID: 931592129},
			Chat: telegram.Chat{ID: -1004325835124, IsForum: true},
			Text: "/agy SLOW",
		})
	}()
	time.Sleep(150 * time.Millisecond)
	disp.HandleMessage(ctx, &telegram.Message{
		MessageID: 1004, MessageThreadID: 2,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -1004325835124, IsForum: true},
		ReplyToMessage: replyTarget,
		Text: "/agy stop",
	})
	wg.Wait()
	if !strings.Contains(sender.lastMsg(), "Sinyal stop dikirim") {
		t.Fatalf("reply + /agy stop did not stop turn: %q", sender.lastMsg())
	}

	// P0-1: ReapIdleSessions running concurrently during warm acquisition must NOT kill the session
	disp.HandleMessage(ctx, &telegram.Message{
		MessageID: 1005, MessageThreadID: 2,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -1004325835124, IsForum: true},
		Text: "/agy warm_init",
	})
	time.Sleep(30 * time.Millisecond)
	// Hammer ReapIdleSessions(1ms) concurrently with prompts
	stopReap := make(chan struct{})
	var reapWG sync.WaitGroup
	reapWG.Add(1)
	go func() {
		defer reapWG.Done()
		for {
			select {
			case <-stopReap:
				return
			default:
				disp.ReapIdleSessions(1 * time.Millisecond)
				time.Sleep(2 * time.Millisecond)
			}
		}
	}()
	for i := 0; i < 4; i++ {
		disp.HandleMessage(ctx, &telegram.Message{
			MessageID: int64(1010 + i), MessageThreadID: 2,
			From: &telegram.User{ID: 931592129},
			Chat: telegram.Chat{ID: -1004325835124, IsForum: true},
			Text: "/agy ping",
		})
		if !strings.Contains(sender.lastMsg(), "AGY:ping") {
			close(stopReap)
			reapWG.Wait()
			t.Fatalf("concurrent reaper broke prompt %d: %q", i, sender.lastMsg())
		}
	}
	close(stopReap)
	reapWG.Wait()

	// P0-2: During active hanging stream-json turn, /agy new is rejected as busy and /agy stop cancels in <2s
	hangBin := filepath.Join(tmp, "hang-agy")
	_ = os.WriteFile(hangBin, []byte("#!/usr/bin/env python3\nimport time\ntime.sleep(30)\n"), 0o755)
	cfgSlow := cfg
	cfgSlow.AgyBinary = hangBin
	dispSlow := NewDispatcher(cfgSlow, st, sender, nil)
	defer dispSlow.Shutdown()

	spawnDone := make(chan struct{})
	start := time.Now()
	go func() {
		defer close(spawnDone)
		dispSlow.HandleMessage(ctx, &telegram.Message{
			MessageID: 2001, MessageThreadID: 8,
			From: &telegram.User{ID: 931592129},
			Chat: telegram.Chat{ID: -1004325835124, IsForum: true},
			Text: "/agy hello hang stream",
		})
	}()
	time.Sleep(80 * time.Millisecond)
	dispSlow.HandleMessage(ctx, &telegram.Message{
		MessageID: 2002, MessageThreadID: 8,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -1004325835124, IsForum: true},
		Text: "/agy new",
	})
	if !strings.Contains(sender.lastMsg(), "AGY masih berjalan") {
		t.Fatalf("expected /agy new busy during active turn, got %q", sender.lastMsg())
	}
	dispSlow.HandleMessage(ctx, &telegram.Message{
		MessageID: 2003, MessageThreadID: 8,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -1004325835124, IsForum: true},
		Text: "/agy stop",
	})
	if !strings.Contains(sender.lastMsg(), "Sinyal stop dikirim") {
		t.Fatalf("expected /agy stop confirmation during active turn, got %q", sender.lastMsg())
	}
	select {
	case <-spawnDone:
		if elapsed := time.Since(start); elapsed > 2*time.Second {
			t.Fatalf("hanging turn did not cancel quickly: %s", elapsed)
		}
	case <-time.After(3 * time.Second):
		t.Fatal("hanging stream-json turn was not cancelled by /agy stop")
	}
}

func TestDispatcherPhase2AndCacheCleanupAndSlashHints(t *testing.T) {
	tmp := t.TempDir()
	cacheDir := filepath.Join(tmp, "cache")
	inboundDir := filepath.Join(cacheDir, "inbound")
	otherDir := filepath.Join(cacheDir, "other")
	_ = os.MkdirAll(inboundDir, 0o700)
	_ = os.MkdirAll(otherDir, 0o700)

	oldFile := filepath.Join(inboundDir, "old.jpg")
	newFile := filepath.Join(inboundDir, "fresh.jpg")
	otherOld := filepath.Join(otherDir, "keep.zip")
	_ = os.WriteFile(oldFile, []byte("old"), 0o600)
	_ = os.WriteFile(newFile, []byte("new"), 0o600)
	_ = os.WriteFile(otherOld, []byte("keep"), 0o600)
	tenDaysAgo := time.Now().Add(-10 * 24 * time.Hour)
	_ = os.Chtimes(oldFile, tenDaysAgo, tenDaysAgo)
	_ = os.Chtimes(otherOld, tenDaysAgo, tenDaysAgo)

	if removed := CleanInboundCache(cacheDir, 7*24*time.Hour); removed != 1 {
		t.Fatalf("CleanInboundCache removed %d, want 1", removed)
	}
	if _, err := os.Stat(oldFile); !os.IsNotExist(err) {
		t.Fatal("expected old inbound file removed")
	}
	if _, err := os.Stat(newFile); err != nil {
		t.Fatal("fresh inbound file should remain")
	}
	if _, err := os.Stat(otherOld); err != nil {
		t.Fatal("non-inbound cache file should never be touched")
	}

	zipFile := filepath.Join(cacheDir, "out.zip")
	_ = os.WriteFile(zipFile, []byte("PK"), 0o600)
	cfg := config.Config{
		HomeDir:              tmp,
		HermesDir:            tmp,
		CacheDir:             cacheDir,
		AgyBinary:            writeFakeAgyBinary(t, zipFile),
		BotUsername:          "agentsensebot",
		OwnerID:              "931592129",
		AllowedChats:         map[string]struct{}{"-1004325835124": {}},
		TurnTimeout:          10 * time.Second,
		ProgressEditInterval: 20 * time.Millisecond,
		ProgressCharLimit:    3500,
		TypingInterval:       500 * time.Millisecond,
		MaxAttachBytes:       50 * 1024 * 1024,
		MaxInboundBytes:      20 * 1024 * 1024,
	}
	st, err := state.Open(filepath.Join(tmp, "state.json"))
	if err != nil {
		t.Fatal(err)
	}
	defer st.Close()

	fbSrv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"choices":[{"message":{"content":"NR_OK"}}]}`))
	}))
	defer fbSrv.Close()

	sender := &failDocSender{}
	fb := fallback.NewClient("ninerouter", fbSrv.URL, "advisor-or-reviewer", "k", tmp)
	disp := NewDispatcher(cfg, st, sender, fb)
	defer disp.Shutdown()
	ctx := context.Background()

	// Fallback media message in /agy off mode returns helpful text-only notice
	mOffMedia := &telegram.Message{
		MessageID: 3001, MessageThreadID: 2,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -1004325835124, IsForum: true},
		Photo: []telegram.PhotoSize{{FileID: "p1"}},
	}
	disp.HandleMessage(ctx, mOffMedia)
	if !strings.Contains(sender.lastMsg(), "hanya mendukung teks") {
		t.Fatalf("expected fallback media hint, got %q", sender.lastMsg())
	}

	// /start shows HelpText; in sticky ON mode, /status without /agy prefix returns helpful hint
	disp.HandleMessage(ctx, &telegram.Message{
		MessageID: 3002, MessageThreadID: 2,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -1004325835124, IsForum: true},
		Text: "/start",
	})
	if !strings.Contains(sender.lastMsg(), "Perintah AGY:") {
		t.Fatalf("/start should show HelpText, got %q", sender.lastMsg())
	}
	disp.HandleMessage(ctx, &telegram.Message{
		MessageID: 3003, MessageThreadID: 2,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -1004325835124, IsForum: true},
		Text: "/agy on",
	})
	disp.HandleMessage(ctx, &telegram.Message{
		MessageID: 3004, MessageThreadID: 2,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -1004325835124, IsForum: true},
		Text: "/status",
	})
	if !strings.Contains(sender.lastMsg(), "Pakai prefix /agy") {
		t.Fatalf("expected /agy prefix hint, got %q", sender.lastMsg())
	}

	// P1-5: Failed SendDocument notifies Owner instead of failing silently
	disp.HandleMessage(ctx, &telegram.Message{
		MessageID: 3005, MessageThreadID: 2,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -1004325835124, IsForum: true},
		Text: "SEND_ZIP",
	})
	if !strings.Contains(sender.lastMsg(), "Gagal mengirim lampiran out.zip") {
		t.Fatalf("expected SendDocument failure notice, got %q", sender.lastMsg())
	}

	// P0-4 & H2: last_user_msg_ts:<chat>:<thread> recorded on conversational messages (not control commands)
	if ts, err := st.GetKV("last_user_msg_ts:-1004325835124:2"); err != nil || ts == "" {
		t.Fatalf("expected last_user_msg_ts:-1004325835124:2 recorded, got (%q, %v)", ts, err)
	}
}

func TestDispatcherV009PathsMediaCommandTimestampFinalizeRaceStopAndShutdown(t *testing.T) {
	tmp := t.TempDir()
	cacheDir := filepath.Join(tmp, "cache")
	_ = os.MkdirAll(cacheDir, 0o700)
	zipFile := filepath.Join(cacheDir, "out.zip")
	_ = os.WriteFile(zipFile, []byte("PK"), 0o600)
	inboundImg := filepath.Join(cacheDir, "cap.jpg")
	_ = os.WriteFile(inboundImg, []byte("JPG"), 0o600)

	fbSrv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"choices":[{"message":{"content":"NR_PATH_OK"}}]}`))
	}))
	defer fbSrv.Close()

	cfg := config.Config{
		HomeDir:              tmp,
		HermesDir:            tmp,
		CacheDir:             cacheDir,
		AgyBinary:            writeFakeAgyBinary(t, zipFile),
		BotUsername:          "agentsensebot",
		OwnerID:              "931592129",
		AllowedChats:         map[string]struct{}{"-1004325835124": {}, "-1004421355449": {}},
		TurnTimeout:          10 * time.Second,
		ProgressEditInterval: 10 * time.Millisecond,
		ProgressCharLimit:    3500,
		TypingInterval:       500 * time.Millisecond,
		MaxAttachBytes:       50 * 1024 * 1024,
		MaxInboundBytes:      20 * 1024 * 1024,
	}
	st, err := state.Open(filepath.Join(tmp, "state.json"))
	if err != nil {
		t.Fatal(err)
	}
	defer st.Close()

	sender := &slowEditSender{recordSender: recordSender{inbound: inboundImg}}
	fb := fallback.NewClient("ninerouter", fbSrv.URL, "advisor-or-reviewer", "k", tmp)
	disp := NewDispatcher(cfg, st, sender, fb)
	defer disp.Shutdown()
	ctx := context.Background()

	mk := func(id, chat, thread int64, txt string) *telegram.Message {
		return &telegram.Message{
			MessageID:       id,
			MessageThreadID: thread,
			From:            &telegram.User{ID: 931592129},
			Chat:            telegram.Chat{ID: chat, IsForum: true},
			Text:            txt,
		}
	}

	// 1. C1 & H2: /home/... path in sticky OFF reaches fallback; /agy status in daily chat MUST NOT record last_user_msg_ts:-1004421355449:5
	disp.HandleMessage(ctx, mk(1, -1004325835124, 2, "/home/agentops/AUDIT.md baca ini"))
	if sender.lastMsg() != "NR_PATH_OK" {
		t.Fatalf("C1 path in sticky OFF dropped: %q", sender.lastMsg())
	}
	disp.HandleMessage(ctx, mk(2, -1004421355449, 5, "/agy status"))
	if ts, _ := st.GetKV("last_user_msg_ts:-1004421355449:5"); ts != "" {
		t.Fatalf("H2: control command /agy status should NOT record last_user_msg_ts for topic 5, got %q", ts)
	}

	// 2. L1: replying with plain text to an earlier media message in /agy off must NOT download media
	replyWithMedia := &telegram.Message{
		MessageID: 88,
		Caption:   "foto lama",
		Photo:     []telegram.PhotoSize{{FileID: "old-p"}},
	}
	mOffReply := mk(3, -1004325835124, 2, "balas teks saja")
	mOffReply.ReplyToMessage = replyWithMedia
	sender.mu.Lock()
	sender.inboundErr = os.ErrPermission // would fail if DownloadMedia were called
	sender.mu.Unlock()
	disp.HandleMessage(ctx, mOffReply)
	if sender.lastMsg() != "NR_PATH_OK" {
		t.Fatalf("L1 fallback should skip media download on replied message, got %q", sender.lastMsg())
	}
	sender.mu.Lock()
	sender.inboundErr = nil
	sender.mu.Unlock()

	// 3. C1 & H5: sticky ON passes /home/... and /plan..., and photo with bare `/agy` caption forwards attachment
	disp.HandleMessage(ctx, mk(4, -1004325835124, 2, "/agy on"))
	disp.HandleMessage(ctx, mk(5, -1004325835124, 2, "/home/agentops/README.md cek ini"))
	if !strings.Contains(sender.lastMsg(), "/home/agentops/README.md") {
		t.Fatalf("C1 path in sticky ON dropped: %q", sender.lastMsg())
	}
	disp.HandleMessage(ctx, mk(6, -1004325835124, 2, "/plan audit"))
	if !strings.Contains(sender.lastMsg(), "/plan audit") {
		t.Fatalf("C1 custom slash command in sticky ON dropped: %q", sender.lastMsg())
	}

	disp.HandleMessage(ctx, mk(7, -1004325835124, 2, "/agy off"))
	mBareAgyPhoto := mk(8, -1004325835124, 2, "")
	mBareAgyPhoto.Caption = "/agy"
	mBareAgyPhoto.Photo = []telegram.PhotoSize{{FileID: "cap1"}}
	disp.HandleMessage(ctx, mBareAgyPhoto)
	if !strings.Contains(sender.lastMsg(), inboundImg) {
		t.Fatalf("H5: bare /agy with photo must prompt AGY with cached attachment, got %q", sender.lastMsg())
	}

	// 4. C2: Slow Telegram SendMessage during bubble.Finalize must keep d.running active so /agy new rejects cleanly
	// without allowing old sess.SessionID to overwrite active in SQLite.
	enteredSend := make(chan struct{})
	sender.mu.Lock()
	sender.sendDelay = 150 * time.Millisecond
	sender.enteredSend = enteredSend
	sender.mu.Unlock()
	doneCh := disp.StartOrdered(ctx, mk(9, -1004325835124, 2, "/agy FINALIZE_TEST"))
	<-enteredSend // deterministic barrier inside bubble.Finalize / deliverResponse while d.running is held
	disp.HandleMessage(ctx, mk(10, -1004325835124, 2, "/agy new"))
	if !strings.Contains(sender.lastMsg(), "AGY masih berjalan") {
		t.Fatalf("C2: /agy new during Finalize should be rejected while turn finalizes, got %q", sender.lastMsg())
	}
	<-doneCh
	sender.mu.Lock()
	sender.sendDelay = 0
	sender.enteredSend = nil
	sender.mu.Unlock()

	// 4.5 C4: /agy stop hammered right after turn start must leave no survivor stream
	c4Bin := filepath.Join(tmp, "c4-agy")
	_ = os.WriteFile(c4Bin, []byte(`#!/usr/bin/env python3
import json, sys, time
for line in sys.stdin:
    print(json.dumps({"event":"init","conversation_id":"sid-c4"}), flush=True)
    time.sleep(5)
`), 0o755)
	cfgC4 := cfg
	cfgC4.AgyBinary = c4Bin
	dispC4 := NewDispatcher(cfgC4, st, sender, nil)
	defer dispC4.Shutdown()
	var c4wg sync.WaitGroup
	c4wg.Add(1)
	go func() {
		defer c4wg.Done()
		dispC4.HandleMessage(ctx, mk(500, -1004325835124, 5, "/agy hi"))
	}()
	time.Sleep(40 * time.Millisecond)
	dispC4.HandleMessage(ctx, mk(501, -1004325835124, 5, "/agy stop"))
	c4wg.Wait()
	if dispC4.hasWarmSession("931592129:-1004325835124:5") && strings.Contains(sender.lastMsg(), "Tidak ada proses AGY aktif") {
		t.Fatalf("C4 race: /agy stop returned inactive while stream survived: %q", sender.lastMsg())
	}

	// 5. M1: Graceful ctx cancellation during active turn marks job "interrupted" (not "failed") and does not spam Telegram
	cancelCtx, cancelFn := context.WithCancel(context.Background())
	dispShutdown := NewDispatcher(cfg, st, sender, nil)
	beforeSD := len(sender.allMsgs())
	sdDone := dispShutdown.StartOrdered(cancelCtx, mk(11, -1004325835124, 8, "/agy SLOW"))
	time.Sleep(120 * time.Millisecond)
	cancelFn()
	dispShutdown.Shutdown()
	if sdDone != nil {
		<-sdDone
	}
	for _, m := range sender.allMsgs()[beforeSD:] {
		if strings.Contains(m, "terputus") || strings.Contains(m, "Router dihentikan") {
			t.Fatalf("M1: SIGTERM cancellation spammed Telegram: %v", m)
		}
	}
	if intr, _ := st.InterruptedCount(); intr == 0 {
		t.Fatal("M1: expected cancelled turn job marked as interrupted in sqlite")
	}

	// 6. Standalone Windows/laptop UX: DefaultStickyOn=true routes plain DM immediately,
	// `/agy off` explicitly disables it, and plain chat without Hermes reports clear hint.
	cfgDefOn := cfg
	cfgDefOn.DefaultStickyOn = true
	cfgDefOn.AllowedChats = map[string]struct{}{"931592129": {}}
	stStandalone, err := state.Open(filepath.Join(t.TempDir(), "standalone.json"))
	if err != nil {
		t.Fatal(err)
	}
	defer stStandalone.Close()
	sStandalone := &recordSender{}
	dStandalone := NewDispatcher(cfgDefOn, stStandalone, sStandalone, nil)
	defer dStandalone.Shutdown()

	dStandalone.HandleMessage(ctx, &telegram.Message{
		MessageID: 1, From: &telegram.User{ID: 931592129}, Chat: telegram.Chat{ID: 931592129}, Text: "FIRST_PLAIN_DM",
	})
	if !strings.Contains(sStandalone.lastMsg(), "AGY:FIRST_PLAIN_DM") {
		t.Fatalf("DefaultStickyOn failed on first DM: %q", sStandalone.lastMsg())
	}
	dStandalone.HandleMessage(ctx, &telegram.Message{
		MessageID: 2, From: &telegram.User{ID: 931592129}, Chat: telegram.Chat{ID: 931592129}, Text: "/agy off",
	})
	dStandalone.HandleMessage(ctx, &telegram.Message{
		MessageID: 3, From: &telegram.User{ID: 931592129}, Chat: telegram.Chat{ID: 931592129}, Text: "AFTER_OFF",
	})
	if !strings.Contains(sStandalone.lastMsg(), "Mode sticky AGY sedang OFF") {
		t.Fatalf("standalone /agy off hint failed: %q", sStandalone.lastMsg())
	}
}

func TestV016StandaloneUIDirectSlashProjectWorkDirAndReasoning(t *testing.T) {
	tmp := t.TempDir()
	home := filepath.Join(tmp, "home")
	projRoot := filepath.Join(home, "Projects")
	projAlpha := filepath.Join(projRoot, "app-alpha")
	projBeta := filepath.Join(projRoot, "beta-repo")
	_ = os.MkdirAll(projAlpha, 0o700)
	_ = os.MkdirAll(projBeta, 0o700)
	_ = os.WriteFile(filepath.Join(projAlpha, "go.mod"), []byte("module alpha\n"), 0o600)
	_ = os.WriteFile(filepath.Join(projBeta, ".git"), []byte("gitdir: x\n"), 0o600)

	bin := filepath.Join(tmp, "fake-ui-agy")
	script := `#!/usr/bin/env python3
import json, os, sys
cwd = os.getcwd()
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    msg = json.loads(line).get("message", {}).get("content", "")
    print(json.dumps({"event": "init", "conversation_id": "11111111-2222-3333-4444-555555555555"}), flush=True)
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 1, "step_type": "thinking", "thinking": "Analisa project di " + os.path.basename(cwd)}}), flush=True)
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 2, "step_type": "tool", "state": "ACTIVE", "tool_name": "read_file", "tool_info": {"name": "read_file", "parameters": {"Path": "main.go"}}}}), flush=True)
    print(json.dumps({"event": "result", "result": {"conversation_id": "11111111-2222-3333-4444-555555555555", "status": "SUCCESS", "response": f"CWD={cwd}|MSG={msg}"}}), flush=True)
`
	if err := os.WriteFile(bin, []byte(script), 0o755); err != nil {
		t.Fatal(err)
	}

	st, err := state.Open(filepath.Join(tmp, "state.json"))
	if err != nil {
		t.Fatal(err)
	}
	defer st.Close()

	cfg := config.Config{
		HomeDir:              home,
		HermesDir:            filepath.Join(home, ".hermes"),
		RuntimeDir:           tmp,
		CacheDir:             filepath.Join(tmp, "cache"),
		AgyBinary:            bin,
		BotUsername:          "laptop_agy_bot",
		OwnerID:              "931592129",
		AllowedChats:         map[string]struct{}{"-100777": {}},
		TurnTimeout:          10 * time.Second,
		SessionIdleTTL:       5 * time.Minute,
		ProgressEditInterval: 5 * time.Millisecond,
		ProgressCharLimit:    3500,
		TypingInterval:       time.Second,
		FallbackMode:         "pause",
		DefaultStickyOn:      true,
		DirectSlash:          true,
		DefaultReasoning:     true,
		ProjectsDir:          projRoot,
	}

	sender := &recordSender{}
	disp := NewDispatcher(cfg, st, sender, nil)
	defer disp.Shutdown()
	ctx := context.Background()

	// 1. Pure forum_topic_created service message binds "App Alpha" -> Projects/app-alpha without error
	disp.HandleMessage(ctx, &telegram.Message{
		MessageID: 1, MessageThreadID: 42,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -100777, IsForum: true},
		ForumTopicCreated: &telegram.ForumTopicEvent{Name: "App Alpha"},
	})
	if gotDir, _ := st.GetProjectDir("931592129", "-100777", "42"); gotDir != projAlpha {
		t.Fatalf("topic auto-bind = %q, want %q", gotDir, projAlpha)
	}

	// 2. Plain prompt spawns AGY inside app-alpha directory and renders thinking + tool + Stop button
	disp.HandleMessage(ctx, &telegram.Message{
		MessageID: 2, MessageThreadID: 42,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -100777, IsForum: true},
		Text: "cek status",
	})
	if !strings.Contains(sender.lastMsg(), "CWD="+projAlpha) {
		t.Fatalf("expected CWD=%s, got %q", projAlpha, sender.lastMsg())
	}
	allText := strings.Join(append(sender.allMsgs(), sender.edits...), "\n")
	if !strings.Contains(allText, "Analisa project di app-alpha") || !strings.Contains(allText, "read_file") {
		t.Fatalf("expected live reasoning + tool call in progress bubble, got: %s", allText)
	}

	// 3. Direct /cd switches topic workDir to beta-repo and spawns subsequent turn there
	disp.HandleMessage(ctx, &telegram.Message{
		MessageID: 3, MessageThreadID: 42,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -100777, IsForum: true},
		Text: "/cd beta-repo",
	})
	disp.HandleMessage(ctx, &telegram.Message{
		MessageID: 4, MessageThreadID: 42,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -100777, IsForum: true},
		Text: "cek beta",
	})
	if !strings.Contains(sender.lastMsg(), "CWD="+projBeta) {
		t.Fatalf("expected /cd switch to CWD=%s, got %q", projBeta, sender.lastMsg())
	}

	// 4. Direct /menu & inline callback actions work end-to-end
	disp.HandleMessage(ctx, &telegram.Message{
		MessageID: 5, MessageThreadID: 42,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -100777, IsForum: true},
		Text: "/menu",
	})
	disp.HandleCallback(ctx, &telegram.CallbackQuery{
		ID: "cb1", From: &telegram.User{ID: 931592129},
		Message: &telegram.Message{MessageID: 50, MessageThreadID: 42, Chat: telegram.Chat{ID: -100777, IsForum: true}},
		Data: "agy:project",
	})
	disp.HandleCallback(ctx, &telegram.CallbackQuery{
		ID: "cb2", From: &telegram.User{ID: 931592129},
		Message: &telegram.Message{MessageID: 50, MessageThreadID: 42, Chat: telegram.Chat{ID: -100777, IsForum: true}},
		Data: "agy:reason",
	})
	if rOn, _ := st.IsReasoningDefault("931592129", "-100777", "42", true); rOn {
		t.Fatal("expected agy:reason callback to toggle reasoning OFF")
	}

	// Verify reasoning OFF suppresses thinking lines while keeping tool calls
	beforeOffIdx := len(sender.allMsgs())
	beforeOffEditIdx := len(sender.edits)
	disp.HandleMessage(ctx, &telegram.Message{
		MessageID: 7, MessageThreadID: 42,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -100777, IsForum: true},
		Text: "tanpa reasoning",
	})
	afterOffText := strings.Join(append(sender.allMsgs()[beforeOffIdx:], sender.edits[beforeOffEditIdx:]...), "\n")
	if strings.Contains(afterOffText, "Analisa project di") || !strings.Contains(afterOffText, "read_file") {
		t.Fatalf("reasoning OFF should hide thinking while keeping tool calls, got: %s", afterOffText)
	}

	// Verify agy:pset:1, agy:mset:sonnet high, agy:sessions, agy:resume:1, and agy:new callbacks
	disp.HandleCallback(ctx, &telegram.CallbackQuery{
		ID: "cb3", From: &telegram.User{ID: 931592129},
		Message: &telegram.Message{MessageID: 50, MessageThreadID: 42, Chat: telegram.Chat{ID: -100777, IsForum: true}},
		Data: "agy:pset:1",
	})
	if curDir, _ := st.GetProjectDir("931592129", "-100777", "42"); curDir != projAlpha {
		t.Fatalf("expected agy:pset:1 to bind %q, got %q", projAlpha, curDir)
	}
	disp.HandleCallback(ctx, &telegram.CallbackQuery{
		ID: "cb4", From: &telegram.User{ID: 931592129},
		Message: &telegram.Message{MessageID: 50, MessageThreadID: 42, Chat: telegram.Chat{ID: -100777, IsForum: true}},
		Data: "agy:mset:sonnet high",
	})
	if m, _ := st.GetModel("931592129", "-100777", "42"); m != "claude-sonnet-5-5-high" {
		t.Fatalf("expected agy:mset:sonnet high -> claude-sonnet-5-5-high, got %q", m)
	}
	disp.HandleCallback(ctx, &telegram.CallbackQuery{
		ID: "cb5", From: &telegram.User{ID: 931592129},
		Message: &telegram.Message{MessageID: 50, MessageThreadID: 42, Chat: telegram.Chat{ID: -100777, IsForum: true}},
		Data: "agy:sessions",
	})
	disp.HandleCallback(ctx, &telegram.CallbackQuery{
		ID: "cb6", From: &telegram.User{ID: 931592129},
		Message: &telegram.Message{MessageID: 50, MessageThreadID: 42, Chat: telegram.Chat{ID: -100777, IsForum: true}},
		Data: "agy:resume:1",
	})
	if curCID, _ := st.Current("931592129", "-100777", "42"); curCID == "" {
		t.Fatal("expected agy:resume:1 to select active conversation")
	}
	disp.HandleCallback(ctx, &telegram.CallbackQuery{
		ID: "cb7", From: &telegram.User{ID: 931592129},
		Message: &telegram.Message{MessageID: 50, MessageThreadID: 42, Chat: telegram.Chat{ID: -100777, IsForum: true}},
		Data: "agy:new",
	})
	if curCID, _ := st.Current("931592129", "-100777", "42"); curCID != "" {
		t.Fatalf("expected agy:new to clear active conversation, got %q", curCID)
	}

	if !disp.IsFastStop(&telegram.Message{
		MessageID: 6, MessageThreadID: 42,
		From: &telegram.User{ID: 931592129},
		Chat: telegram.Chat{ID: -100777, IsForum: true},
		Text: "/stop",
	}) {
		t.Fatal("DirectSlash /stop must trigger IsFastStop")
	}
}

type slowEditSender struct {
	recordSender
	sendDelay   time.Duration
	enteredSend chan struct{}
}

func (s *slowEditSender) SendMessage(ctx context.Context, c, th, text string, html, notify bool) (int64, error) {
	s.mu.Lock()
	d := s.sendDelay
	ch := s.enteredSend
	if ch != nil {
		s.enteredSend = nil
	}
	s.mu.Unlock()
	if ch != nil {
		close(ch)
	}
	if d > 0 {
		time.Sleep(d)
	}
	return s.recordSender.SendMessage(ctx, c, th, text, html, notify)
}

type failDocSender struct {
	recordSender
}

func (f *failDocSender) SendDocument(_ context.Context, _, _, _, _ string, _ bool) error {
	return os.ErrPermission
}
