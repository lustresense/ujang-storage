package telegram

import (
	"context"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"
)

func TestAuthAndForumGeneralNormalization(t *testing.T) {
	allowed := map[string]struct{}{
		"-1004325835124": {},
		"-1004421355449": {},
		"931592129":      {},
	}

	okMsg := &Message{
		MessageID:       10,
		MessageThreadID: 2,
		From:            &User{ID: 931592129},
		Chat:            Chat{ID: -1004325835124, IsForum: true},
		Text:            "/agy@agentsensebot hello",
	}
	if !Authorized(okMsg, "931592129", allowed) {
		t.Fatal("owner message should be authorized")
	}
	if !MatchesAgyCommand(okMsg) || StripAgyCommand(okMsg.Text) != "hello" {
		t.Fatalf("MatchesAgyCommand/StripAgyCommand failed")
	}

	// Forum General topic sends MessageThreadID=0 while Chat.IsForum=true -> must normalize to "1"
	genMsg := &Message{
		MessageID: 11,
		From:      &User{ID: 931592129},
		Chat:      Chat{ID: -1004421355449, IsForum: true},
		Text:      "/agy on",
	}
	if got := NormalizeThread(genMsg); got != "1" {
		t.Fatalf("forum General thread = %q, want 1", got)
	}

	// Non-forum DM -> "0"
	dmMsg := &Message{
		MessageID: 12,
		From:      &User{ID: 931592129},
		Chat:      Chat{ID: 931592129, IsForum: false},
		Text:      "hi",
	}
	if got := NormalizeThread(dmMsg); got != "0" {
		t.Fatalf("DM thread = %q, want 0", got)
	}

	// Unauthorized cases
	if Authorized(&Message{From: &User{ID: 123}, Chat: Chat{ID: -1004325835124}, Text: "x"}, "931592129", allowed) {
		t.Fatal("non-owner must be rejected")
	}
	if Authorized(&Message{From: &User{ID: 931592129, IsBot: true}, Chat: Chat{ID: -1004325835124}, Text: "x"}, "931592129", allowed) {
		t.Fatal("bot must be rejected")
	}
	if Authorized(&Message{From: &User{ID: 931592129}, Chat: Chat{ID: -999}, Text: "x"}, "931592129", allowed) {
		t.Fatal("unknown chat must be rejected")
	}
	if Authorized(&Message{From: &User{ID: 931592129}, Chat: Chat{ID: -1004325835124}, ForwardDate: 123, Text: "x"}, "931592129", allowed) {
		t.Fatal("forwarded message must be rejected")
	}
	if Authorized(&Message{From: &User{ID: 931592129}, Chat: Chat{ID: -1004325835124}, SenderChat: &Chat{ID: 1}, Text: "x"}, "931592129", allowed) {
		t.Fatal("sender_chat message must be rejected")
	}
}

func TestMarkdownToHTMLAndSplit(t *testing.T) {
	md := "# **Judul Bold**\nHalo **bos** <script> & `a<b` [link](https://example.com) [`local.go`](file:///tmp/x.go)\n```go\nfmt.Println(1 < 2)\n```"
	out := MarkdownToHTML(md)
	if strings.Contains(out, "<script>") {
		t.Fatalf("raw HTML not escaped: %s", out)
	}
	if !strings.Contains(out, "<b>Judul Bold</b>") || strings.Contains(out, "<b><b>") || !strings.Contains(out, "<b>bos</b>") {
		t.Fatalf("bold/heading mismatch or nested <b><b>: %s", out)
	}
	if !strings.Contains(out, `<a href="https://example.com">link</a>`) {
		t.Fatalf("https link missing: %s", out)
	}
	if !strings.Contains(out, `<code>local.go</code>`) || strings.Contains(out, `<code><code>`) || strings.Contains(out, `file://`) {
		t.Fatalf("backticked file:// link should render clean single <code>: %s", out)
	}
	if !strings.Contains(out, `<pre><code class="language-go">fmt.Println(1 &lt; 2)</code></pre>`) {
		t.Fatalf("code block missing: %s", out)
	}

	// Fenced code block spanning across chunk split must be auto-closed and reopened cleanly
	bigCode := "```text\n" + strings.Repeat("├── file_item_line_long_name.go\n", 45) + "```"
	codeChunks := SplitText(bigCode, 500)
	if len(codeChunks) < 2 {
		t.Fatalf("expected >=2 code chunks, got %d", len(codeChunks))
	}
	for i, c := range codeChunks {
		if !strings.HasPrefix(c, "```text\n") || !strings.HasSuffix(c, "```") {
			t.Fatalf("code chunk %d not properly fenced: %q", i, c)
		}
	}

	longText := strings.Repeat("baris tes panjang\n", 300)
	chunks := SplitText(longText, 1000)
	if len(chunks) < 5 {
		t.Fatalf("expected >=5 chunks, got %d", len(chunks))
	}
	for i, c := range chunks {
		if len([]rune(c)) > 1000 {
			t.Fatalf("chunk %d exceeds limit: %d", i, len([]rune(c)))
		}
	}
}

func TestOutboundAttachmentSafety(t *testing.T) {
	root := t.TempDir()
	cacheDir := filepath.Join(root, "cache")
	outsideDir := filepath.Join(root, "outside")
	_ = os.MkdirAll(cacheDir, 0o700)
	_ = os.MkdirAll(outsideDir, 0o700)

	good := filepath.Join(cacheDir, "report.zip")
	_ = os.WriteFile(good, []byte("PK\x03\x04"), 0o600)

	badExt := filepath.Join(cacheDir, "script.sh")
	_ = os.WriteFile(badExt, []byte("echo hi"), 0o600)

	outside := filepath.Join(outsideDir, "secret.txt")
	_ = os.WriteFile(outside, []byte("nope"), 0o600)

	escapeLink := filepath.Join(cacheDir, "escape.txt")
	_ = os.Symlink(outside, escapeLink)

	raw := strings.Join([]string{
		"MEDIA:" + good,
		"MEDIA:" + good, // duplicate
		"MEDIA:" + badExt,
		"MEDIA:" + outside,
		"MEDIA:" + escapeLink,
		"Selesai bos.",
	}, "\n")

	cleaned, paths := ExtractOutboundAttachments(raw, cacheDir, 50*1024*1024)
	if len(paths) != 1 || filepath.Base(paths[0]) != "report.zip" {
		t.Fatalf("expected only report.zip, got %v", paths)
	}
	if !strings.Contains(cleaned, "Selesai bos.") || strings.Contains(cleaned, good) {
		t.Fatalf("unexpected cleaned text: %q", cleaned)
	}
}

func TestClientHTMLFallbackRetry429DocumentAndDownload(t *testing.T) {
	var mu sync.Mutex
	sendCalls := 0
	retry429Done := false
	gotMultipartName := ""

	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		switch {
		case strings.HasSuffix(r.URL.Path, "/sendMessage"):
			var body map[string]any
			_ = json.NewDecoder(r.Body).Decode(&body)
			mu.Lock()
			sendCalls++
			callNo := sendCalls
			r429 := retry429Done
			if !r429 {
				retry429Done = true
			}
			mu.Unlock()

			if !r429 {
				_, _ = w.Write([]byte(`{"ok":false,"error_code":429,"description":"Too Many Requests","parameters":{"retry_after":1}}`))
				return
			}
			if body["parse_mode"] == "HTML" && callNo == 2 {
				_, _ = w.Write([]byte(`{"ok":false,"error_code":400,"description":"Bad Request: can't parse entities"}`))
				return
			}
			_, _ = w.Write([]byte(`{"ok":true,"result":{"message_id":77}}`))

		case strings.HasSuffix(r.URL.Path, "/sendDocument"):
			mr, err := r.MultipartReader()
			if err == nil {
				for {
					part, err := mr.NextPart()
					if err == io.EOF {
						break
					}
					if part.FormName() == "document" {
						mu.Lock()
						gotMultipartName = part.FileName()
						mu.Unlock()
					}
					_, _ = io.Copy(io.Discard, part)
				}
			}
			_, _ = w.Write([]byte(`{"ok":true,"result":{"message_id":88}}`))

		case strings.HasSuffix(r.URL.Path, "/getFile"):
			_, _ = w.Write([]byte(`{"ok":true,"result":{"file_id":"f1","file_size":5,"file_path":"docs/test.txt"}}`))

		case strings.HasSuffix(r.URL.Path, "/file/botFAKE_TOKEN/docs/test.txt"):
			w.Header().Set("Content-Type", "text/plain")
			_, _ = w.Write([]byte("HELLO"))

		default:
			_, _ = w.Write([]byte(`{"ok":true,"result":true}`))
		}
	}))
	defer srv.Close()

	cli := NewClient("FAKE_TOKEN", srv.URL)
	ctx := context.Background()

	id, err := cli.SendMessage(ctx, "-1004325835124", "2", "Halo **bos**", true, true)
	if err != nil || id != 77 {
		t.Fatalf("SendMessage fallback/429 failed: id=%d err=%v", id, err)
	}

	tmp := t.TempDir()
	docPath := filepath.Join(tmp, "bundle.zip")
	_ = os.WriteFile(docPath, []byte("PK123"), 0o600)
	if err := cli.SendDocument(ctx, "-1004325835124", "2", docPath, "bundle.zip", true); err != nil {
		t.Fatalf("SendDocument failed: %v", err)
	}
	if gotMultipartName != "bundle.zip" {
		t.Fatalf("multipart filename = %q, want bundle.zip", gotMultipartName)
	}

	dl, err := cli.DownloadMedia(ctx, "f1", filepath.Join(tmp, "in"), "c_1", "note.txt", 1024)
	if err != nil {
		t.Fatalf("DownloadMedia failed: %v", err)
	}
	b, _ := os.ReadFile(dl)
	if string(b) != "HELLO" {
		t.Fatalf("downloaded content = %q, want HELLO", string(b))
	}
}

type fakeSender struct {
	mu    sync.Mutex
	sends []string
	edits []string
	typed int
}

func (f *fakeSender) SendMessage(_ context.Context, _, _, text string, _, _ bool) (int64, error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	f.sends = append(f.sends, text)
	return int64(len(f.sends)), nil
}
func (f *fakeSender) EditMessage(_ context.Context, _ string, _ int64, text string, _ bool) error {
	f.mu.Lock()
	defer f.mu.Unlock()
	f.edits = append(f.edits, text)
	return nil
}
func (f *fakeSender) EditMessageRaw(_ context.Context, _ string, _ int64, _ string, _ string, _ any) error {
	return nil
}
func (f *fakeSender) AnswerCallbackQuery(_ context.Context, _, _ string, _ bool) error { return nil }
func (f *fakeSender) SendTyping(_ context.Context, _, _ string) error {
	f.mu.Lock()
	defer f.mu.Unlock()
	f.typed++
	return nil
}
func (f *fakeSender) SendDocument(_ context.Context, _, _, _, _ string, _ bool) error { return nil }
func (f *fakeSender) DownloadMedia(_ context.Context, _, _, _, _ string, _ int64) (string, error) {
	return "", nil
}

func TestProgressBubbleDedupAndFinalize(t *testing.T) {
	fs := &fakeSender{}
	pb := NewProgressBubble(fs, "-1004325835124", "2", 30*time.Millisecond, 100, 100*time.Millisecond)
	ctx := context.Background()

	pb.AddLine(ctx, `📖 read_file: "a.go"`)
	pb.AddLine(ctx, `📖 read_file: "a.go"`)
	pb.AddLine(ctx, `💻 run_command: "go test"`)
	pb.Finalize(ctx)

	fs.mu.Lock()
	defer fs.mu.Unlock()
	if len(fs.sends) != 1 || len(fs.edits) == 0 {
		t.Fatalf("expected 1 send + >=1 edit, got sends=%d edits=%d", len(fs.sends), len(fs.edits))
	}
	last := fs.edits[len(fs.edits)-1]
	if !strings.Contains(last, "(×2)") || !strings.Contains(last, "go test") {
		t.Fatalf("unexpected final bubble: %q", last)
	}
}

type slowFakeSender struct {
	fakeSender
}

func (s *slowFakeSender) SendMessage(ctx context.Context, c, th, text string, h, n bool) (int64, error) {
	time.Sleep(25 * time.Millisecond)
	return s.fakeSender.SendMessage(ctx, c, th, text, h, n)
}

func TestProgressBubbleConcurrentSubMillisecondNeverDuplicates(t *testing.T) {
	ss := &slowFakeSender{}
	pb := NewProgressBubble(ss, "-1004325835124", "2", 15*time.Millisecond, 3500, 200*time.Millisecond)
	ctx := context.Background()

	var wg sync.WaitGroup
	for i := 0; i < 8; i++ {
		wg.Add(1)
		go func(idx int) {
			defer wg.Done()
			pb.AddLine(ctx, "📖 read_file")
		}(i)
	}
	wg.Wait()
	pb.Finalize(ctx)

	ss.mu.Lock()
	defer ss.mu.Unlock()
	if len(ss.sends) != 1 {
		t.Fatalf("expected exactly 1 initial bubble under concurrent AddLine, got %d", len(ss.sends))
	}
}

func TestProgressBubbleSplitAndTyping(t *testing.T) {
	fs := &fakeSender{}
	pb := NewProgressBubble(fs, "-1004325835124", "2", 5*time.Millisecond, 30, 15*time.Millisecond)
	ctx := context.Background()
	pb.StartTyping(ctx)
	time.Sleep(40 * time.Millisecond)

	pb.AddLine(ctx, "12345678901234567890")
	pb.AddLine(ctx, "abcdefghijklmnopqrst") // exceeds charLimit=30 -> splits into 2nd bubble
	pb.Finalize(ctx)

	fs.mu.Lock()
	defer fs.mu.Unlock()
	if fs.typed < 2 {
		t.Fatalf("expected >=2 typing ticks, got %d", fs.typed)
	}
	if len(fs.sends) < 2 {
		t.Fatalf("expected auto-split into >=2 bubbles, got %d sends", len(fs.sends))
	}
}

func TestInboundMediaExtractionAndFilenameSanitize(t *testing.T) {
	cases := []*Message{
		{Document: &Document{FileID: "d1", FileName: "../../evil name.md", MimeType: "text/markdown"}},
		{Photo: []PhotoSize{{FileID: "p_small"}, {FileID: "p_big"}}},
		{Voice: &MediaFile{FileID: "v1"}},
		{Audio: &MediaFile{FileID: "a1"}},
		{Video: &MediaFile{FileID: "vid1"}},
		{Animation: &MediaFile{FileID: "an1"}},
		{VideoNote: &MediaFile{FileID: "vn1"}},
	}
	for i, m := range cases {
		if !m.HasMedia() {
			t.Fatalf("case %d HasMedia=false", i)
		}
		info, ok := ExtractInboundMedia(m)
		if !ok || info.FileID == "" {
			t.Fatalf("case %d ExtractInboundMedia failed", i)
		}
	}
	if info, _ := ExtractInboundMedia(cases[1]); info.FileID != "p_big" {
		t.Fatalf("expected largest photo p_big, got %q", info.FileID)
	}
	if s := SanitizeFilename("../../a/b c:d.zip"); strings.Contains(s, "/") || strings.Contains(s, "..") {
		t.Fatalf("unsafe filename: %q", s)
	}
	longName := strings.Repeat("x", 150) + ".pdf"
	if s := SanitizeFilename(longName); len(s) > 120 || !strings.HasSuffix(s, ".pdf") {
		t.Fatalf("long filename not truncated safely: %q", s)
	}
}

type memOffsetStore struct {
	mu sync.Mutex
	m  map[string]string
}

func (s *memOffsetStore) GetKV(k string) (string, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.m[k], nil
}
func (s *memOffsetStore) SetKV(k, v string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.m[k] = v
	return nil
}

func TestPollerClientEndpointsAndTokenScrub(t *testing.T) {
	var mu sync.Mutex
	pollStep := 0
	editCalls := 0
	docCalls := 0
	gotAnswer := false
	gotTyping := false

	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		switch {
		case strings.HasSuffix(r.URL.Path, "/getUpdates"):
			mu.Lock()
			pollStep++
			step := pollStep
			mu.Unlock()
			if step == 1 {
				_, _ = w.Write([]byte(`{"ok":true,"result":[{"update_id":10,"message":{"message_id":1,"chat":{"id":-1004325835124,"is_forum":true},"from":{"id":931592129},"text":"hi"}},{"update_id":11,"callback_query":{"id":"cb1","from":{"id":931592129},"data":"da:start:t1"}}]}`))
				return
			}
			_, _ = w.Write([]byte(`{"ok":true,"result":[]}`))
		case strings.HasSuffix(r.URL.Path, "/editMessageText"):
			var body map[string]any
			_ = json.NewDecoder(r.Body).Decode(&body)
			mu.Lock()
			editCalls++
			ec := editCalls
			mu.Unlock()
			if ec == 1 && body["parse_mode"] == "HTML" {
				_, _ = w.Write([]byte(`{"ok":false,"error_code":400,"description":"Bad Request: can't parse entities"}`))
				return
			}
			if ec == 3 {
				_, _ = w.Write([]byte(`{"ok":false,"error_code":400,"description":"Bad Request: message is not modified"}`))
				return
			}
			_, _ = w.Write([]byte(`{"ok":true,"result":true}`))
		case strings.HasSuffix(r.URL.Path, "/answerCallbackQuery"):
			mu.Lock()
			gotAnswer = true
			mu.Unlock()
			_, _ = w.Write([]byte(`{"ok":true,"result":true}`))
		case strings.HasSuffix(r.URL.Path, "/sendChatAction"):
			mu.Lock()
			gotTyping = true
			mu.Unlock()
			_, _ = w.Write([]byte(`{"ok":true,"result":true}`))
		case strings.HasSuffix(r.URL.Path, "/sendDocument"):
			_, _ = io.Copy(io.Discard, r.Body)
			mu.Lock()
			docCalls++
			dc := docCalls
			mu.Unlock()
			if dc == 1 {
				_, _ = w.Write([]byte(`{"ok":false,"error_code":429,"description":"Too Many Requests","parameters":{"retry_after":1}}`))
				return
			}
			_, _ = w.Write([]byte(`{"ok":true,"result":{"message_id":99}}`))
		default:
			_, _ = w.Write([]byte(`{"ok":true,"result":true}`))
		}
	}))
	defer srv.Close()

	cli := NewClient("999999:SUPER_SECRET_BOT_TOKEN", srv.URL)
	ctx, cancel := context.WithCancel(context.Background())

	// Exercise EditMessage HTML fallback + not-modified swallow + EditMessageRaw + AnswerCallbackQuery + SendTyping + SendDocument 429 retry
	if err := cli.EditMessage(ctx, "-1004325835124", 1, "**hi**", true); err != nil {
		t.Fatalf("EditMessage fallback failed: %v", err)
	}
	if err := cli.EditMessage(ctx, "-1004325835124", 1, "same", false); err != nil {
		t.Fatalf("EditMessage not-modified should be nil: %v", err)
	}
	if err := cli.EditMessageRaw(ctx, "-1004325835124", 1, "<b>x</b>", "HTML", nil); err != nil {
		t.Fatalf("EditMessageRaw failed: %v", err)
	}
	if err := cli.AnswerCallbackQuery(ctx, "cb1", "ok", false); err != nil || !gotAnswer {
		t.Fatalf("AnswerCallbackQuery failed: %v", err)
	}
	if err := cli.SendTyping(ctx, "-1004325835124", "2"); err != nil || !gotTyping {
		t.Fatalf("SendTyping failed: %v", err)
	}
	tmpDoc := filepath.Join(t.TempDir(), "retry.txt")
	_ = os.WriteFile(tmpDoc, []byte("ok"), 0o600)
	if err := cli.SendDocument(ctx, "-1004325835124", "2", tmpDoc, "retry.txt", true); err != nil || docCalls != 2 {
		t.Fatalf("SendDocument 429 retry failed: err=%v calls=%d", err, docCalls)
	}

	// Token scrubbing on network error
	badCli := NewClient("999999:SUPER_SECRET_BOT_TOKEN", "http://127.0.0.1:1")
	if _, err := badCli.GetUpdates(ctx, 0, 1); err == nil || strings.Contains(err.Error(), "SUPER_SECRET_BOT_TOKEN") {
		t.Fatalf("token leaked in error: %v", err)
	}

	// Poller end-to-end: message + callback + persisted offset
	store := &memOffsetStore{m: make(map[string]string)}
	gotMsg := make(chan string, 1)
	gotCB := make(chan string, 1)
	poller := NewPoller(cli, store, time.Second,
		func(_ context.Context, m *Message) { gotMsg <- m.Text },
		func(_ context.Context, cb *CallbackQuery) { gotCB <- cb.Data },
	)

	go func() { _ = poller.Run(ctx) }()
	select {
	case txt := <-gotMsg:
		if txt != "hi" {
			t.Fatalf("poller msg = %q", txt)
		}
	case <-time.After(3 * time.Second):
		t.Fatal("timeout waiting for poller msg")
	}
	select {
	case data := <-gotCB:
		if data != "da:start:t1" {
			t.Fatalf("poller cb = %q", data)
		}
	case <-time.After(3 * time.Second):
		t.Fatal("timeout waiting for poller cb")
	}
	cancel()

	if off, _ := store.GetKV(offsetKVKey); off != "12" {
		t.Fatalf("persisted update offset = %q, want 12", off)
	}
}

func TestPhase2MediaMarkdownRetryProgressAndPollerCoalesce(t *testing.T) {
	// 1. P1-6: MEDIA:~/... + spaced filename + .docx/.mp3 + symlink escape blocked
	home := t.TempDir()
	cacheDir := filepath.Join(home, ".hermes", "cache")
	outsideDir := filepath.Join(home, "secret")
	_ = os.MkdirAll(cacheDir, 0o700)
	_ = os.MkdirAll(outsideDir, 0o700)

	docxPath := filepath.Join(cacheDir, "my report.docx")
	mp3Path := filepath.Join(cacheDir, "voice.mp3")
	_ = os.WriteFile(docxPath, []byte("DOCX"), 0o600)
	_ = os.WriteFile(mp3Path, []byte("MP3"), 0o600)
	escapeFile := filepath.Join(outsideDir, "passwd")
	_ = os.WriteFile(escapeFile, []byte("x"), 0o600)
	_ = os.Symlink(escapeFile, filepath.Join(cacheDir, "escape.txt"))

	rawMedia := strings.Join([]string{
		"MEDIA:~/.hermes/cache/my report.docx",
		"MEDIA:file://" + mp3Path,
		"MEDIA:~/.hermes/cache/escape.txt",
		"Terlampir.",
	}, "\n")
	cleaned, paths := ExtractOutboundAttachmentsWithHome(rawMedia, cacheDir, home, 50*1024*1024)
	if len(paths) != 2 || filepath.Base(paths[0]) != "my report.docx" || filepath.Base(paths[1]) != "voice.mp3" {
		t.Fatalf("MEDIA:~/... + spaced/docx/mp3 mismatch: %v", paths)
	}
	if !strings.Contains(cleaned, "Terlampir.") || strings.Contains(cleaned, "my report.docx") || strings.Contains(cleaned, "voice.mp3") {
		t.Fatalf("unexpected cleaned text: %q", cleaned)
	}
	if got := expandMediaPath(`~\.hermes\cache\pic.png`, "/tmp/winhome"); got != filepath.Join("/tmp/winhome", filepath.FromSlash(`.hermes\cache\pic.png`)) {
		t.Fatalf("expandMediaPath Windows tilde mismatch: %q", got)
	}
	if got := expandMediaPath("file:///C:/Users/USER%2006/.agy-tg/cache/pic.png", "/tmp/winhome"); got != filepath.FromSlash("C:/Users/USER 06/.agy-tg/cache/pic.png") {
		t.Fatalf("expandMediaPath file:/// Windows URI mismatch: %q", got)
	}
	if got := expandMediaPath(`file://C:\Users\USER 06\.agy-tg\cache\pic.png`, "/tmp/winhome"); got != filepath.FromSlash(`C:\Users\USER 06\.agy-tg\cache\pic.png`) {
		t.Fatalf("expandMediaPath file://C:\\ Windows path mismatch: %q", got)
	}

	// 2. P2-2: MarkdownToHTML (4-backtick, wiki parens URL, italic, strike, blockquote, bullet safety) + multibyte SplitText
	md := "````md\n```inner```\n````\n[wiki](https://en.wikipedia.org/wiki/Foo_(bar)) ~~lama~~ *miring*\n* bullet item\n> baris 1\n> baris 2"
	htmlOut := MarkdownToHTML(md)
	for _, want := range []string{
		"<pre><code class=\"language-md\">```inner```</code></pre>",
		`<a href="https://en.wikipedia.org/wiki/Foo_(bar)">wiki</a>`,
		"<s>lama</s>",
		"<i>miring</i>",
		"* bullet item",
		"<blockquote>baris 1\nbaris 2</blockquote>",
	} {
		if !strings.Contains(htmlOut, want) {
			t.Fatalf("MarkdownToHTML missing %q in:\n%s", want, htmlOut)
		}
	}

	arabicLong := strings.Repeat("بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ 🌟\n", 200)
	arChunks := SplitText(arabicLong, 500)
	if len(arChunks) < 5 {
		t.Fatalf("expected >=5 multibyte chunks, got %d", len(arChunks))
	}
	for i, c := range arChunks {
		if len([]rune(c)) > 500 {
			t.Fatalf("multibyte chunk %d exceeded 500 runes: %d", i, len([]rune(c)))
		}
	}

	// 3. P1-5 & P2-2: 502 retry, 400 thread-not-found strip retry, and HTML >4096 sub-split
	var mu sync.Mutex
	calls := 0
	saw502Retry := false
	sawNoThreadRetry := false
	sawPlainFallback := false
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		if strings.HasSuffix(r.URL.Path, "/sendMessage") {
			var body map[string]any
			_ = json.NewDecoder(r.Body).Decode(&body)
			mu.Lock()
			calls++
			c := calls
			mu.Unlock()
			if c == 1 {
				w.WriteHeader(http.StatusBadGateway)
				_, _ = w.Write([]byte(`{"ok":false,"error_code":502,"description":"Bad Gateway"}`))
				return
			}
			if c == 2 {
				saw502Retry = true
				if _, hasTID := body["message_thread_id"]; hasTID {
					_, _ = w.Write([]byte(`{"ok":false,"error_code":400,"description":"Bad Request: message thread not found"}`))
					return
				}
			}
			if _, hasTID := body["message_thread_id"]; !hasTID {
				sawNoThreadRetry = true
			}
			if body["parse_mode"] != "HTML" {
				sawPlainFallback = true
			}
			if txt, _ := body["text"].(string); len([]rune(txt)) > 4096 {
				_, _ = w.Write([]byte(`{"ok":false,"error_code":400,"description":"Bad Request: message is too long"}`))
				return
			}
			_, _ = w.Write([]byte(`{"ok":true,"result":{"message_id":123}}`))
			return
		}
		_, _ = w.Write([]byte(`{"ok":true,"result":true}`))
	}))
	defer srv.Close()

	cli := NewClient("FAKE_TOK", srv.URL)
	if _, err := cli.SendMessage(context.Background(), "931592129", "20409", "Tes", true, true); err != nil {
		t.Fatalf("SendMessage 502 + thread-not-found retry failed: %v", err)
	}
	if !saw502Retry || !sawNoThreadRetry {
		t.Fatalf("expected 502 retry and thread-strip retry: 502=%v nothread=%v", saw502Retry, sawNoThreadRetry)
	}
	// Expandable HTML text (< & > repeated 1400 times -> 3500 runes raw, >10000 chars HTML) must split and stay HTML
	heavyEscapes := strings.Repeat("<tag>& ", 500)
	if _, err := cli.SendMessage(context.Background(), "931592129", "0", heavyEscapes, true, true); err != nil {
		t.Fatalf("SendMessage heavy HTML expansion failed: %v", err)
	}
	if sawPlainFallback {
		t.Fatal("oversized HTML chunk should sub-split in HTML mode rather than falling back to plain text")
	}

	// 4. P2-1: ProgressBubble failed edit must still flush on Finalize
	fsFail := &failOnceSender{}
	pb := NewProgressBubble(fsFail, "-1004325835124", "2", 5*time.Millisecond, 3500, 200*time.Millisecond)
	pb.AddLine(context.Background(), "line 1")
	pb.AddLine(context.Background(), "line 2")
	time.Sleep(25 * time.Millisecond) // allow throttled flush to attempt edit and fail
	pb.Finalize(context.Background()) // must retry and deliver "line 1\nline 2"
	fsFail.mu.Lock()
	editsCopy := append([]string(nil), fsFail.edits...)
	fsFail.mu.Unlock()
	if len(editsCopy) == 0 || !strings.Contains(editsCopy[len(editsCopy)-1], "line 2") {
		t.Fatalf("Finalize did not recover failed live edit: %v", editsCopy)
	}

	// 5. P2-6: Case-insensitive StripBotMention
	if got := StripBotMention("/agy@AgentSenseBot status", "agentsensebot"); got != "/agy status" {
		t.Fatalf("case-insensitive StripBotMention = %q", got)
	}

	// 6. P1-1: Poller batch ordering + media_group_id album coalescing + fastStop bypass
	var pollMu sync.Mutex
	pollCalls := 0
	pollSrv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		if strings.HasSuffix(r.URL.Path, "/getUpdates") {
			pollMu.Lock()
			pollCalls++
			step := pollCalls
			pollMu.Unlock()
			if step == 1 {
				_, _ = w.Write([]byte(`{"ok":true,"result":[
					{"update_id":1,"message":{"message_id":10,"chat":{"id":-1004325835124,"is_forum":true},"message_thread_id":2,"from":{"id":931592129},"text":"/agy on"}},
					{"update_id":2,"message":{"message_id":11,"chat":{"id":-1004325835124,"is_forum":true},"message_thread_id":2,"from":{"id":931592129},"text":"prompt kedua"}},
					{"update_id":3,"message":{"message_id":12,"media_group_id":"mg-99","chat":{"id":-1004325835124,"is_forum":true},"message_thread_id":2,"from":{"id":931592129},"caption":"album ini","photo":[{"file_id":"f1"}]}},
					{"update_id":4,"message":{"message_id":13,"media_group_id":"mg-99","chat":{"id":-1004325835124,"is_forum":true},"message_thread_id":2,"from":{"id":931592129},"photo":[{"file_id":"f2"}]}},
					{"update_id":5,"message":{"message_id":14,"media_group_id":"mg-99","chat":{"id":-1004325835124,"is_forum":true},"message_thread_id":2,"from":{"id":931592129},"photo":[{"file_id":"f3"}]}},
					{"update_id":6,"message":{"message_id":15,"chat":{"id":-1004325835124,"is_forum":true},"message_thread_id":2,"from":{"id":931592129},"text":"/agy stop"}}
				]}`))
				return
			}
			_, _ = w.Write([]byte(`{"ok":true,"result":[]}`))
			return
		}
		_, _ = w.Write([]byte(`{"ok":true,"result":true}`))
	}))
	defer pollSrv.Close()

	pCli := NewClient("T", pollSrv.URL)
	pStore := &memOffsetStore{m: make(map[string]string)}
	poller := NewPoller(pCli, pStore, time.Second, nil, nil)
	poller.SetCoalesceWindow(30*time.Millisecond, 150*time.Millisecond)

	var seenMu sync.Mutex
	var events []string
	var albumMediaCount int
	pCtx, pCancel := context.WithCancel(context.Background())
	poller.SetOrderedDispatch(
		func(_ context.Context, m *Message) <-chan struct{} {
			seenMu.Lock()
			if m.MediaGroupID == "mg-99" {
				albumMediaCount = len(ExtractAllInboundMedia(m))
				events = append(events, "ALBUM:"+m.Caption)
			} else {
				events = append(events, m.Text)
			}
			seenMu.Unlock()
			return nil
		},
		func(m *Message) bool { return strings.TrimSpace(m.Text) == "/agy stop" },
	)

	go func() { _ = poller.Run(pCtx) }()
	deadline := time.Now().Add(3 * time.Second)
	for time.Now().Before(deadline) {
		seenMu.Lock()
		n := len(events)
		seenMu.Unlock()
		if n >= 4 {
			break
		}
		time.Sleep(15 * time.Millisecond)
	}
	pCancel()

	seenMu.Lock()
	defer seenMu.Unlock()
	if albumMediaCount != 3 {
		t.Fatalf("expected 3 coalesced album photos, got %d (events=%v)", albumMediaCount, events)
	}
	// Verify "/agy on" preceded "prompt kedua" strictly in topic order
	onIdx, pIdx := -1, -1
	for i, ev := range events {
		if ev == "/agy on" {
			onIdx = i
		} else if ev == "prompt kedua" {
			pIdx = i
		}
	}
	if onIdx < 0 || pIdx < 0 || onIdx > pIdx {
		t.Fatalf("expected /agy on before prompt kedua, got events=%v", events)
	}
}

type failOnceSender struct {
	fakeSender
	failed bool
}

func (f *failOnceSender) EditMessage(ctx context.Context, chatID string, messageID int64, text string, html bool) error {
	f.mu.Lock()
	if !f.failed {
		f.failed = true
		f.mu.Unlock()
		return os.ErrDeadlineExceeded
	}
	f.mu.Unlock()
	return f.fakeSender.EditMessage(ctx, chatID, messageID, text, html)
}

func TestV009PollerShutdownRaceNoHOLBlockingDocCancelAndMarkdown(t *testing.T) {
	// 1. M4 MarkdownToHTML italic globs & SplitText indentation/fence length invariant
	globs := "cek *.go dan *.md serta src/*.go dan cmd/*.md, file*.go, 2*3*4, tapi *miring* dan (*ok*) plus cek *.go dan *valid*"
	htmlGlob := MarkdownToHTML(globs)
	for _, preserved := range []string{"cek *.go dan *.md", "src/*.go dan cmd/*.md", "file*.go", "2*3*4"} {
		if !strings.Contains(htmlGlob, preserved) {
			t.Fatalf("MarkdownToHTML mangled glob %q in %q", preserved, htmlGlob)
		}
	}
	if !strings.Contains(htmlGlob, "<i>miring</i>") || !strings.Contains(htmlGlob, "(<i>ok</i>)") || !strings.Contains(htmlGlob, "<i>valid</i>") {
		t.Fatalf("MarkdownToHTML missed valid italics in %q", htmlGlob)
	}

	pyCode := "```python\ndef fn():\n    a = 1\n    b = 2\n    c = 3\n    d = 4\n    e = 5\n    return a + b + c + d + e\n```"
	pyChunks := SplitText(pyCode, 65)
	if len(pyChunks) < 2 {
		t.Fatalf("expected multi-chunk split for pyCode, got %d", len(pyChunks))
	}
	for i, c := range pyChunks {
		if len([]rune(c)) > 65 {
			t.Fatalf("SplitText chunk %d exceeded limit 65: len=%d %q", i, len([]rune(c)), c)
		}
	}
	if !strings.Contains(strings.Join(pyChunks, "\n"), "\n    return ") {
		t.Fatalf("SplitText dropped indentation inside code fence: %v", pyChunks)
	}

	// 2. H8 sendDocumentOnce cancellation under -race
	slowUploadSrv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		time.Sleep(80 * time.Millisecond)
		w.WriteHeader(http.StatusOK)
		_, _ = w.Write([]byte(`{"ok":true,"result":{"message_id":1}}`))
	}))
	defer slowUploadSrv.Close()
	docPath := filepath.Join(t.TempDir(), "big.bin")
	_ = os.WriteFile(docPath, []byte(strings.Repeat("ABCD", 32*1024)), 0o600)
	upCli := NewClient("TOK", slowUploadSrv.URL)
	upCtx, upCancel := context.WithTimeout(context.Background(), 15*time.Millisecond)
	_, _ = upCli.sendDocumentOnce(upCtx, "1", "0", docPath, "cap", false)
	upCancel()

	// 3. C3 Concurrent Poller shutdown while media groups & fastStop are firing
	for iter := 0; iter < 15; iter++ {
		srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.Header().Set("Content-Type", "application/json")
			_, _ = w.Write([]byte(`{"ok":true,"result":[]}`))
		}))
		pCli := NewClient("T", srv.URL)
		poller := NewPoller(pCli, nil, time.Second, nil, nil)
		poller.SetCoalesceWindow(5*time.Millisecond, 15*time.Millisecond)
		pCtx, pCancel := context.WithCancel(context.Background())
		poller.SetOrderedDispatch(
			func(_ context.Context, _ *Message) <-chan struct{} {
				done := make(chan struct{})
				go func() {
					time.Sleep(5 * time.Millisecond)
					close(done)
				}()
				return done
			},
			func(m *Message) bool { return m.Text == "/agy stop" },
		)
		runDone := make(chan struct{})
		go func() {
			defer close(runDone)
			_ = poller.Run(pCtx)
		}()
		poller.enqueueMessage(pCtx, &Message{
			MessageID: 1, MediaGroupID: "mg1", MessageThreadID: 2,
			Chat: Chat{ID: -1004325835124, IsForum: true}, Photo: []PhotoSize{{FileID: "p1"}},
		})
		poller.enqueueMessage(pCtx, &Message{
			MessageID: 2, MessageThreadID: 2,
			Chat: Chat{ID: -1004325835124, IsForum: true}, Text: "/agy stop",
		})
		time.Sleep(5 * time.Millisecond)
		pCancel()
		<-runDone
		srv.Close()
	}

	// 4. M4 Poller topicQueue non-blocking: flooding topic 1 (>80 blocked msgs) must NOT block topic 2
	poller2 := NewPoller(NewClient("T", "http://127.0.0.1:1"), nil, time.Second, nil, nil)
	blockCh := make(chan struct{})
	topic2Got := make(chan string, 1)
	p2Ctx, p2Cancel := context.WithCancel(context.Background())
	poller2.SetOrderedDispatch(
		func(_ context.Context, m *Message) <-chan struct{} {
			if m.MessageThreadID == 2 {
				<-blockCh
			} else if m.MessageThreadID == 8 {
				topic2Got <- m.Text
			}
			return nil
		},
		nil,
	)
	for i := 0; i < 80; i++ {
		poller2.pushToTopicQueue(p2Ctx, "-1004325835124:2", &Message{
			MessageID: int64(i + 1), MessageThreadID: 2, Chat: Chat{ID: -1004325835124, IsForum: true}, Text: "flood",
		})
	}
	poller2.pushToTopicQueue(p2Ctx, "-1004325835124:8", &Message{
		MessageID: 999, MessageThreadID: 8, Chat: Chat{ID: -1004325835124, IsForum: true}, Text: "FAST_OTHER_TOPIC",
	})
	select {
	case got := <-topic2Got:
		if got != "FAST_OTHER_TOPIC" {
			t.Fatalf("unexpected topic 8 msg: %q", got)
		}
	case <-time.After(1 * time.Second):
		close(blockCh)
		p2Cancel()
		t.Fatal("topic 2 flood blocked topic 8 dispatch (HOL blocking)")
	}
	close(blockCh)
	p2Cancel()
}

type markupFakeSender struct {
	fakeSender
	markups []any
}

func (m *markupFakeSender) SendMessageWithMarkup(ctx context.Context, chatID, threadID, text string, htmlMode, notify bool, replyMarkup any) (int64, error) {
	m.mu.Lock()
	m.markups = append(m.markups, replyMarkup)
	m.mu.Unlock()
	return m.SendMessage(ctx, chatID, threadID, text, htmlMode, notify)
}

func (m *markupFakeSender) EditMessageWithMarkup(ctx context.Context, chatID string, messageID int64, text string, htmlMode bool, replyMarkup any) error {
	m.mu.Lock()
	m.markups = append(m.markups, replyMarkup)
	m.mu.Unlock()
	return m.EditMessage(ctx, chatID, messageID, text, htmlMode)
}

func TestV016MarkupStopButtonThinkingAndTopicTitle(t *testing.T) {
	msg := &Message{
		ReplyToMessage: &Message{
			ForumTopicCreated: &ForumTopicEvent{Name: "Project Alpha"},
		},
	}
	if got := msg.TopicTitle(); got != "Project Alpha" {
		t.Fatalf("TopicTitle = %q, want Project Alpha", got)
	}

	var gotCommands bool
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		if strings.HasSuffix(r.URL.Path, "/setMyCommands") {
			gotCommands = true
		}
		_, _ = w.Write([]byte(`{"ok":true,"result":true}`))
	}))
	defer srv.Close()
	cli := NewClient("TOK", srv.URL)
	if err := cli.SetMyCommands(context.Background(), []BotCommand{{Command: "new", Description: "New session"}}); err != nil || !gotCommands {
		t.Fatalf("SetMyCommands failed: got=%v err=%v", gotCommands, err)
	}

	ms := &markupFakeSender{}
	pb := NewProgressBubble(ms, "100", "2", 5*time.Millisecond, 3500, time.Second)
	pb.SetShowReasoning(true)
	pb.SetStopCallback("agy:stop")
	pb.UpdateThinking(context.Background(), "💭 Cek satu")
	pb.UpdateThinking(context.Background(), "💭 Cek satu dua")
	pb.AddLine(context.Background(), "📖 read_file: \"a.go\"")
	pb.Finalize(context.Background())

	ms.mu.Lock()
	defer ms.mu.Unlock()
	joined := strings.Join(ms.edits, "\n")
	if len(ms.sends) != 1 || !strings.Contains(joined, "💭 Cek satu dua") || strings.Contains(joined, "💭 Cek satu\n💭 Cek satu dua") {
		t.Fatalf("UpdateThinking in-place mismatch: sends=%v edits=%v", ms.sends, ms.edits)
	}
	if len(ms.markups) < 2 {
		t.Fatalf("expected active Stop markup then cleared markup on Finalize, got %v", ms.markups)
	}
	lastMarkup, ok := ms.markups[len(ms.markups)-1].(InlineKeyboardMarkup)
	if !ok || len(lastMarkup.InlineKeyboard) != 0 {
		t.Fatalf("expected empty inline_keyboard on Finalize, got %#v", ms.markups[len(ms.markups)-1])
	}
}
