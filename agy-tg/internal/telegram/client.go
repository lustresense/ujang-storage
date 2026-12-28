package telegram

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"mime/multipart"
	"net"
	"net/http"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"time"
)

// Sender is the minimal Telegram delivery contract used by router, progress, and cron.
type Sender interface {
	SendMessage(ctx context.Context, chatID, threadID, text string, htmlMode, notify bool) (int64, error)
	EditMessage(ctx context.Context, chatID string, messageID int64, text string, htmlMode bool) error
	EditMessageRaw(ctx context.Context, chatID string, messageID int64, text string, parseMode string, replyMarkup any) error
	AnswerCallbackQuery(ctx context.Context, callbackID, text string, showAlert bool) error
	SendTyping(ctx context.Context, chatID, threadID string) error
	SendDocument(ctx context.Context, chatID, threadID, filePath, caption string, notify bool) error
	DownloadMedia(ctx context.Context, fileID, destDir, prefix, fileName string, maxBytes int64) (string, error)
}

// MarkupSender extends Sender with inline-keyboard send/edit helpers.
type MarkupSender interface {
	Sender
	SendMessageWithMarkup(ctx context.Context, chatID, threadID, text string, htmlMode, notify bool, replyMarkup any) (int64, error)
	EditMessageWithMarkup(ctx context.Context, chatID string, messageID int64, text string, htmlMode bool, replyMarkup any) error
}

// Client is a lightweight direct HTTP Telegram Bot API client.
type Client struct {
	token   string
	apiBase string
	http    *http.Client
	poll    *http.Client
	upload  *http.Client
}

// CloseIdleConnections drops pooled keep-alive sockets (useful after laptop sleep/network switch).
func (c *Client) CloseIdleConnections() {
	if c == nil {
		return
	}
	if c.http != nil {
		c.http.CloseIdleConnections()
	}
	if c.poll != nil {
		c.poll.CloseIdleConnections()
	}
	if c.upload != nil {
		c.upload.CloseIdleConnections()
	}
}

// seedTelegramIPv4 mirrors Hermes's TelegramFallbackTransport seed IPs for
// networks where api.telegram.org IPv6 is blackholed or local DNS flaps.
var seedTelegramIPv4 = []string{"149.154.167.220", "149.154.166.110"}

func newTelegramTransport() *http.Transport {
	dialer := &net.Dialer{
		Timeout:   10 * time.Second,
		KeepAlive: 30 * time.Second,
	}
	return &http.Transport{
		Proxy:               http.ProxyFromEnvironment,
		MaxIdleConns:        16,
		MaxIdleConnsPerHost: 8,
		IdleConnTimeout:     60 * time.Second,
		TLSHandshakeTimeout: 10 * time.Second,
		DialContext: func(ctx context.Context, network, addr string) (net.Conn, error) {
			host, port, err := net.SplitHostPort(addr)
			if err != nil {
				return dialer.DialContext(ctx, network, addr)
			}
			// Always prefer IPv4 first with a short per-attempt timeout so
			// blackholed routes fail over quickly to seed IPv4 endpoints.
			dctx, cancel := context.WithTimeout(ctx, 4*time.Second)
			conn, err := dialer.DialContext(dctx, "tcp4", addr)
			cancel()
			if err == nil {
				return conn, nil
			}
			if strings.EqualFold(host, "api.telegram.org") {
				for _, ip := range seedTelegramIPv4 {
					sctx, scancel := context.WithTimeout(ctx, 4*time.Second)
					conn, err := dialer.DialContext(sctx, "tcp4", net.JoinHostPort(ip, port))
					scancel()
					if err == nil {
						return conn, nil
					}
				}
			}
			return dialer.DialContext(ctx, network, addr)
		},
	}
}

// NewClient constructs a Telegram Bot API client against apiBase (default https://api.telegram.org).
func NewClient(token, apiBase string) *Client {
	if apiBase == "" {
		apiBase = "https://api.telegram.org"
	}
	apiBase = strings.TrimRight(apiBase, "/")
	tr := newTelegramTransport()
	return &Client{
		token:   token,
		apiBase: apiBase,
		http:    &http.Client{Transport: tr, Timeout: 60 * time.Second},
		poll:    &http.Client{Transport: tr, Timeout: 45 * time.Second},
		upload:  &http.Client{Transport: tr, Timeout: 3 * time.Minute},
	}
}

type apiResponse struct {
	OK          bool            `json:"ok"`
	Result      json.RawMessage `json:"result,omitempty"`
	ErrorCode   int             `json:"error_code,omitempty"`
	Description string          `json:"description,omitempty"`
	Parameters  *struct {
		RetryAfter int `json:"retry_after,omitempty"`
	} `json:"parameters,omitempty"`
}

func (c *Client) scrub(err error) error {
	if err == nil || c.token == "" {
		return err
	}
	return errors.New(strings.ReplaceAll(err.Error(), c.token, "[BOT_TOKEN]"))
}

func (c *Client) endpoint(method string) string {
	return fmt.Sprintf("%s/bot%s/%s", c.apiBase, c.token, method)
}

func (c *Client) postJSON(ctx context.Context, cli *http.Client, method string, body map[string]any) (json.RawMessage, *apiResponse, error) {
	return c.postJSONWithOpts(ctx, cli, method, body, true)
}

func sleepCtx(ctx context.Context, d time.Duration) error {
	timer := time.NewTimer(d)
	defer timer.Stop()
	select {
	case <-ctx.Done():
		return ctx.Err()
	case <-timer.C:
		return nil
	}
}

func (c *Client) postJSONWithOpts(ctx context.Context, cli *http.Client, method string, body map[string]any, retryTransient bool) (json.RawMessage, *apiResponse, error) {
	raw, err := json.Marshal(body)
	if err != nil {
		return nil, nil, err
	}

	var lastResp *apiResponse
	for attempt := 0; attempt < 3; attempt++ {
		req, err := http.NewRequestWithContext(ctx, http.MethodPost, c.endpoint(method), bytes.NewReader(raw))
		if err != nil {
			return nil, nil, c.scrub(err)
		}
		req.Header.Set("Content-Type", "application/json")

		resp, err := cli.Do(req)
		if err != nil {
			if retryTransient && attempt < 2 && ctx.Err() == nil {
				backoff := 500 * time.Millisecond
				if attempt == 1 {
					backoff = 1500 * time.Millisecond
				}
				if sleepCtx(ctx, backoff) == nil {
					continue
				}
			}
			return nil, nil, c.scrub(err)
		}
		respBytes, readErr := io.ReadAll(io.LimitReader(resp.Body, 8*1024*1024))
		_ = resp.Body.Close()
		if readErr != nil {
			if retryTransient && attempt < 2 && ctx.Err() == nil {
				backoff := 500 * time.Millisecond
				if attempt == 1 {
					backoff = 1500 * time.Millisecond
				}
				if sleepCtx(ctx, backoff) == nil {
					continue
				}
			}
			return nil, nil, c.scrub(readErr)
		}

		var ar apiResponse
		if err := json.Unmarshal(respBytes, &ar); err != nil {
			if retryTransient && resp.StatusCode >= 500 && attempt < 2 && ctx.Err() == nil {
				backoff := 500 * time.Millisecond
				if attempt == 1 {
					backoff = 1500 * time.Millisecond
				}
				if sleepCtx(ctx, backoff) == nil {
					continue
				}
			}
			return nil, nil, fmt.Errorf("telegram %s invalid JSON (status %d)", method, resp.StatusCode)
		}
		lastResp = &ar
		if ar.OK {
			return ar.Result, &ar, nil
		}
		if ar.ErrorCode == 429 && ar.Parameters != nil && ar.Parameters.RetryAfter > 0 && attempt < 2 {
			wait := time.Duration(ar.Parameters.RetryAfter) * time.Second
			if wait > 15*time.Second {
				wait = 15 * time.Second
			}
			if err := sleepCtx(ctx, wait); err != nil {
				return nil, &ar, err
			}
			continue
		}
		if retryTransient && (resp.StatusCode >= 500 || ar.ErrorCode >= 500) && attempt < 2 && ctx.Err() == nil {
			backoff := 500 * time.Millisecond
			if attempt == 1 {
				backoff = 1500 * time.Millisecond
			}
			if sleepCtx(ctx, backoff) == nil {
				continue
			}
		}
		return nil, &ar, fmt.Errorf("telegram %s failed (%d): %s", method, ar.ErrorCode, ar.Description)
	}
	return nil, lastResp, fmt.Errorf("telegram %s failed after retries", method)
}

// GetUpdates long-polls Telegram for new updates starting at offset.
func (c *Client) GetUpdates(ctx context.Context, offset int64, timeoutSec int) ([]Update, error) {
	if timeoutSec <= 0 {
		timeoutSec = 30
	}
	payload := map[string]any{
		"offset":          offset,
		"timeout":         timeoutSec,
		"allowed_updates": []string{"message", "callback_query"},
	}
	res, _, err := c.postJSONWithOpts(ctx, c.poll, "getUpdates", payload, false)
	if err != nil {
		return nil, err
	}
	var updates []Update
	if err := json.Unmarshal(res, &updates); err != nil {
		return nil, fmt.Errorf("decode updates: %w", err)
	}
	return updates, nil
}

// SendMessage sends a text message; if htmlMode is true, oversized HTML expansions
// are sub-split before sending, and HTML parse errors fall back cleanly to plain text.
func (c *Client) SendMessage(ctx context.Context, chatID, threadID, text string, htmlMode, notify bool) (int64, error) {
	return c.SendMessageWithMarkup(ctx, chatID, threadID, text, htmlMode, notify, nil)
}

// SendMessageWithMarkup sends a text message attaching replyMarkup to the final chunk.
func (c *Client) SendMessageWithMarkup(ctx context.Context, chatID, threadID, text string, htmlMode, notify bool, replyMarkup any) (int64, error) {
	if strings.TrimSpace(text) == "" {
		text = "(AGY tidak memberikan respons teks.)"
	}
	chunks := SplitText(text, 3500)
	if htmlMode {
		chunks = splitOversizedHTMLChunks(chunks)
	}
	var lastID int64
	for i, chunk := range chunks {
		var markup any
		if i == len(chunks)-1 {
			markup = replyMarkup
		}
		id, err := c.sendOneWithMarkup(ctx, chatID, threadID, chunk, htmlMode, notify, markup)
		if err != nil {
			return lastID, err
		}
		lastID = id
	}
	return lastID, nil
}

func splitOversizedHTMLChunks(chunks []string) []string {
	var out []string
	for _, c := range chunks {
		if len([]rune(MarkdownToHTML(c))) <= 4000 {
			out = append(out, c)
			continue
		}
		for _, sub := range SplitText(c, 1800) {
			if len([]rune(MarkdownToHTML(sub))) <= 4000 {
				out = append(out, sub)
				continue
			}
			out = append(out, SplitText(sub, 900)...)
		}
	}
	return out
}

func (c *Client) sendOneWithMarkup(ctx context.Context, chatID, threadID, chunk string, htmlMode, notify bool, replyMarkup any) (int64, error) {
	buildBody := func(tid string, useHTML bool) map[string]any {
		body := map[string]any{
			"chat_id":              chatID,
			"disable_notification": !notify,
		}
		if parsedTID, ok := parseThreadID(tid); ok {
			body["message_thread_id"] = parsedTID
		}
		if replyMarkup != nil {
			body["reply_markup"] = replyMarkup
		}
		if useHTML {
			body["text"] = MarkdownToHTML(chunk)
			body["parse_mode"] = "HTML"
		} else {
			body["text"] = chunk
		}
		return body
	}

	attemptSend := func(tid string) (json.RawMessage, *apiResponse, error) {
		res, ar, err := c.postJSON(ctx, c.http, "sendMessage", buildBody(tid, htmlMode))
		if err != nil && htmlMode && ar != nil && ar.ErrorCode == 400 &&
			!strings.Contains(strings.ToLower(ar.Description), "message thread not found") {
			res, ar, err = c.postJSON(ctx, c.http, "sendMessage", buildBody(tid, false))
		}
		return res, ar, err
	}

	res, ar, err := attemptSend(threadID)
	if err != nil && ar != nil && ar.ErrorCode == 400 &&
		strings.Contains(strings.ToLower(ar.Description), "message thread not found") {
		if _, hasThread := parseThreadID(threadID); hasThread {
			log.Printf("telegram sendMessage thread_id=%s not found for chat=%s; retrying without thread_id", threadID, chatID)
			res, _, err = attemptSend("")
		}
	}
	if err != nil {
		return 0, err
	}
	var msg struct {
		MessageID int64 `json:"message_id"`
	}
	_ = json.Unmarshal(res, &msg)
	return msg.MessageID, nil
}

// EditMessage updates an existing message (used for live single-bubble tool progress).
func (c *Client) EditMessage(ctx context.Context, chatID string, messageID int64, text string, htmlMode bool) error {
	return c.EditMessageWithMarkup(ctx, chatID, messageID, text, htmlMode, nil)
}

// EditMessageWithMarkup updates an existing message with Markdown/plain formatting and optional inline keyboard.
func (c *Client) EditMessageWithMarkup(ctx context.Context, chatID string, messageID int64, text string, htmlMode bool, replyMarkup any) error {
	buildBody := func(useHTML bool) map[string]any {
		body := map[string]any{
			"chat_id":    chatID,
			"message_id": messageID,
		}
		if replyMarkup != nil {
			body["reply_markup"] = replyMarkup
		}
		if useHTML {
			body["text"] = MarkdownToHTML(text)
			body["parse_mode"] = "HTML"
		} else {
			body["text"] = text
		}
		return body
	}

	_, ar, err := c.postJSON(ctx, c.http, "editMessageText", buildBody(htmlMode))
	if err != nil && ar != nil && strings.Contains(strings.ToLower(ar.Description), "message is not modified") {
		return nil
	}
	if err != nil && htmlMode && ar != nil && ar.ErrorCode == 400 {
		_, ar2, err2 := c.postJSON(ctx, c.http, "editMessageText", buildBody(false))
		if err2 != nil && ar2 != nil && strings.Contains(strings.ToLower(ar2.Description), "message is not modified") {
			return nil
		}
		return err2
	}
	return err
}

// SetMyCommands registers Telegram's `/` command menu for quick autocomplete UI.
func (c *Client) SetMyCommands(ctx context.Context, commands []BotCommand) error {
	if len(commands) == 0 {
		return nil
	}
	_, _, err := c.postJSONWithOpts(ctx, c.http, "setMyCommands", map[string]any{
		"commands": commands,
	}, false)
	return err
}

// EditMessageRaw updates message text with explicit parse_mode and optional reply_markup.
func (c *Client) EditMessageRaw(ctx context.Context, chatID string, messageID int64, text string, parseMode string, replyMarkup any) error {
	body := map[string]any{
		"chat_id":    chatID,
		"message_id": messageID,
		"text":       text,
	}
	if parseMode != "" {
		body["parse_mode"] = parseMode
	}
	if replyMarkup != nil {
		body["reply_markup"] = replyMarkup
	}
	_, ar, err := c.postJSON(ctx, c.http, "editMessageText", body)
	if err != nil && ar != nil && strings.Contains(strings.ToLower(ar.Description), "message is not modified") {
		return nil
	}
	return err
}

// AnswerCallbackQuery acknowledges an inline keyboard callback button press.
func (c *Client) AnswerCallbackQuery(ctx context.Context, callbackID, text string, showAlert bool) error {
	body := map[string]any{
		"callback_query_id": callbackID,
		"text":              text,
		"show_alert":        showAlert,
	}
	_, _, err := c.postJSON(ctx, c.http, "answerCallbackQuery", body)
	return err
}

// SendTyping emits a "typing" chat action in the target chat/topic.
func (c *Client) SendTyping(ctx context.Context, chatID, threadID string) error {
	body := map[string]any{
		"chat_id": chatID,
		"action":  "typing",
	}
	if tid, ok := parseThreadID(threadID); ok {
		body["message_thread_id"] = tid
	}
	_, _, err := c.postJSONWithOpts(ctx, c.http, "sendChatAction", body, false)
	return err
}

// SendDocument uploads a local file to Telegram via multipart/form-data (up to 50 MiB),
// with automatic retry on HTTP 429, 5xx, transient network errors, and missing thread ID.
func (c *Client) SendDocument(ctx context.Context, chatID, threadID, filePath, caption string, notify bool) error {
	curThread := threadID
	for attempt := 0; attempt < 3; attempt++ {
		ar, err := c.sendDocumentOnce(ctx, chatID, curThread, filePath, caption, notify)
		if err == nil {
			return nil
		}
		if ar != nil && ar.ErrorCode == 400 && strings.Contains(strings.ToLower(ar.Description), "message thread not found") {
			if _, hasThread := parseThreadID(curThread); hasThread {
				log.Printf("telegram sendDocument thread_id=%s not found for chat=%s; retrying without thread_id", curThread, chatID)
				curThread = ""
				continue
			}
		}
		if ar != nil && ar.ErrorCode == 429 && ar.Parameters != nil && ar.Parameters.RetryAfter > 0 && attempt < 2 {
			wait := time.Duration(ar.Parameters.RetryAfter) * time.Second
			if wait > 15*time.Second {
				wait = 15 * time.Second
			}
			if err := sleepCtx(ctx, wait); err != nil {
				return err
			}
			continue
		}
		if (ar == nil || ar.ErrorCode >= 500) && attempt < 2 && ctx.Err() == nil {
			backoff := 500 * time.Millisecond
			if attempt == 1 {
				backoff = 1500 * time.Millisecond
			}
			if sleepCtx(ctx, backoff) == nil {
				continue
			}
		}
		return err
	}
	return errors.New("telegram sendDocument failed after retries")
}

func (c *Client) sendDocumentOnce(ctx context.Context, chatID, threadID, filePath, caption string, notify bool) (*apiResponse, error) {
	f, err := os.Open(filePath)
	if err != nil {
		return nil, err
	}

	pr, pw := io.Pipe()
	writerDone := make(chan struct{})
	mw := multipart.NewWriter(pw)

	go func() {
		defer close(writerDone)
		defer f.Close()
		defer pw.Close()
		defer mw.Close()
		_ = mw.WriteField("chat_id", chatID)
		if tid, ok := parseThreadID(threadID); ok {
			_ = mw.WriteField("message_thread_id", strconv.FormatInt(tid, 10))
		}
		if caption != "" {
			_ = mw.WriteField("caption", caption)
		}
		_ = mw.WriteField("disable_notification", strconv.FormatBool(!notify))
		part, err := mw.CreateFormFile("document", filepath.Base(filePath))
		if err != nil {
			_ = pw.CloseWithError(err)
			return
		}
		if _, err := io.Copy(part, f); err != nil {
			_ = pw.CloseWithError(err)
			return
		}
	}()
	defer func() {
		_ = pr.Close()
		<-writerDone
	}()

	req, err := http.NewRequestWithContext(ctx, http.MethodPost, c.endpoint("sendDocument"), pr)
	if err != nil {
		return nil, c.scrub(err)
	}
	req.Header.Set("Content-Type", mw.FormDataContentType())

	resp, err := c.upload.Do(req)
	if err != nil {
		return nil, c.scrub(err)
	}
	defer resp.Body.Close()

	respBytes, _ := io.ReadAll(io.LimitReader(resp.Body, 2*1024*1024))
	var ar apiResponse
	if err := json.Unmarshal(respBytes, &ar); err != nil {
		return nil, fmt.Errorf("telegram sendDocument invalid JSON (status %d)", resp.StatusCode)
	}
	if !ar.OK {
		return &ar, fmt.Errorf("telegram sendDocument failed (%d): %s", ar.ErrorCode, ar.Description)
	}
	return &ar, nil
}

// DownloadMedia fetches file_path via getFile and streams the bytes safely into destDir.
func (c *Client) DownloadMedia(ctx context.Context, fileID, destDir, prefix, fileName string, maxBytes int64) (string, error) {
	res, _, err := c.postJSON(ctx, c.http, "getFile", map[string]any{"file_id": fileID})
	if err != nil {
		return "", err
	}
	var fi FileInfo
	if err := json.Unmarshal(res, &fi); err != nil {
		return "", fmt.Errorf("decode getFile: %w", err)
	}
	if fi.FilePath == "" {
		return "", errors.New("telegram getFile returned empty file_path")
	}
	if maxBytes > 0 && fi.FileSize > maxBytes {
		return "", fmt.Errorf("inbound media exceeds limit (%d > %d)", fi.FileSize, maxBytes)
	}

	if err := os.MkdirAll(destDir, 0o700); err != nil {
		return "", err
	}
	safeName := SanitizeFilename(fileName)
	if filepath.Ext(safeName) == "" {
		if ext := filepath.Ext(fi.FilePath); ext != "" {
			safeName += ext
		}
	}
	destPath := filepath.Join(destDir, fmt.Sprintf("%s_%s", prefix, safeName))

	dlURL := fmt.Sprintf("%s/file/bot%s/%s", c.apiBase, c.token, strings.TrimLeft(fi.FilePath, "/"))
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, dlURL, nil)
	if err != nil {
		return "", c.scrub(err)
	}
	resp, err := c.upload.Do(req)
	if err != nil {
		return "", c.scrub(err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		return "", fmt.Errorf("telegram file download status %d", resp.StatusCode)
	}

	out, err := os.OpenFile(destPath, os.O_CREATE|os.O_WRONLY|os.O_TRUNC, 0o600)
	if err != nil {
		return "", err
	}
	defer out.Close()

	var reader io.Reader = resp.Body
	if maxBytes > 0 {
		reader = io.LimitReader(resp.Body, maxBytes+1)
	}
	n, err := io.Copy(out, reader)
	if err != nil {
		_ = os.Remove(destPath)
		return "", err
	}
	if maxBytes > 0 && n > maxBytes {
		_ = os.Remove(destPath)
		return "", fmt.Errorf("inbound media exceeded max bytes (%d)", maxBytes)
	}
	abs, err := filepath.Abs(destPath)
	if err != nil {
		return destPath, nil
	}
	return abs, nil
}

func parseThreadID(threadID string) (int64, bool) {
	if threadID == "" || threadID == "0" || threadID == "1" {
		// Note: Telegram Bot API rejects message_thread_id=1 on forum General topic
		// in some clients or ignores it; omitting thread_id posts directly to General!
		return 0, false
	}
	n, err := strconv.ParseInt(threadID, 10, 64)
	if err != nil || n <= 0 {
		return 0, false
	}
	return n, true
}
