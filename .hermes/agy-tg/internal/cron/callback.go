package cron

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"time"

	"agy-tg/internal/redact"
	"agy-tg/internal/telegram"
)

type daVerbSpec struct {
	script       string
	arg          string
	successLabel string
}

var daVerbDispatch = map[string]daVerbSpec{
	"start":      {script: "da-task-action.py", arg: "start", successLabel: "⚡ In progress"},
	"done":       {script: "da-task-action.py", arg: "done", successLabel: "✅ Selesai"},
	"snooze":     {script: "da-task-action.py", arg: "snooze", successLabel: "⏳ Di-snooze +15m"},
	"reschedule": {script: "da-task-action.py", arg: "reschedule", successLabel: "📅 Digeser +1 jam"},
	"pause":      {script: "da-task-action.py", arg: "pause", successLabel: "⏸️ Dijeda"},
}

// CallbackHandler handles Daily Assistant inline keyboard callbacks (`da:<verb>:<task_id>`),
// matching Hermes TelegramAdapter._handle_daily_assistant_callback 1:1.
type CallbackHandler struct {
	ownerID    string
	scriptsDir string
	homeDir    string
	sender     telegram.Sender
}

// NewCallbackHandler constructs an owner-only Daily Assistant callback handler.
func NewCallbackHandler(ownerID, scriptsDir, homeDir string, sender telegram.Sender) *CallbackHandler {
	return &CallbackHandler{
		ownerID:    ownerID,
		scriptsDir: scriptsDir,
		homeDir:    homeDir,
		sender:     sender,
	}
}

// Handle processes one Telegram callback_query update.
func (h *CallbackHandler) Handle(ctx context.Context, cb *telegram.CallbackQuery) {
	if cb == nil {
		return
	}
	if !strings.HasPrefix(cb.Data, "da:") {
		if cb.From != nil && strconv.FormatInt(cb.From.ID, 10) == h.ownerID {
			_ = h.sender.AnswerCallbackQuery(ctx, cb.ID, "", false)
		}
		return
	}
	parts := strings.SplitN(cb.Data, ":", 3)
	if len(parts) != 3 {
		_ = h.sender.AnswerCallbackQuery(ctx, cb.ID, "Invalid daily-assistant data.", false)
		return
	}
	verb, taskID := parts[1], strings.TrimSpace(parts[2])
	if taskID == "" || strings.HasPrefix(taskID, "-") || strings.ContainsAny(taskID, " \t\r\n") {
		_ = h.sender.AnswerCallbackQuery(ctx, cb.ID, "Invalid task ID.", false)
		return
	}

	if cb.From == nil || strconv.FormatInt(cb.From.ID, 10) != h.ownerID {
		_ = h.sender.AnswerCallbackQuery(ctx, cb.ID, "⛔ Kamu tidak diizinkan mengubah task ini.", false)
		return
	}
	if verb == "locked" {
		_ = h.sender.AnswerCallbackQuery(ctx, cb.ID, "⚠️ Tenggat kurang dari 2 jam. Snooze dikunci, wajib segera dikerjakan!", true)
		return
	}

	spec, ok := daVerbDispatch[verb]
	if !ok {
		_ = h.sender.AnswerCallbackQuery(ctx, cb.ID, "Unknown action: "+verb, false)
		return
	}
	scriptPath := filepath.Join(h.scriptsDir, spec.script)
	if _, err := os.Stat(scriptPath); err != nil {
		_ = h.sender.AnswerCallbackQuery(ctx, cb.ID, "❌ "+spec.script+" missing", false)
		return
	}

	tctx, cancel := context.WithTimeout(ctx, 30*time.Second)
	defer cancel()
	cmd := exec.CommandContext(tctx, cronPythonAbs(), scriptPath, taskID, spec.arg)
	configureCronCmd(cmd)
	if h.homeDir != "" {
		cmd.Dir = h.homeDir
		env := SetEnv(os.Environ(), "HOME", h.homeDir)
		env = SetEnv(env, "HERMES_HOME", filepath.Join(h.homeDir, ".hermes"))
		cmd.Env = env
	}

	stdout := &cappedBuffer{limit: maxCronOutputBytes}
	stderr := &cappedBuffer{limit: maxCronOutputBytes}
	cmd.Stdout = stdout
	cmd.Stderr = stderr
	err := cmd.Run()

	label := spec.successLabel
	var newText string
	var newKeyboard [][]map[string]string
	success := false

	if err == nil {
		success = true
		if outStr := strings.TrimSpace(stdout.String()); outStr != "" {
			var parsed struct {
				Label          string                `json:"label"`
				Text           string                `json:"text"`
				InlineKeyboard [][]map[string]string `json:"inline_keyboard"`
			}
			if json.Unmarshal([]byte(outStr), &parsed) == nil {
				if parsed.Label != "" {
					label = parsed.Label
				}
				newText = parsed.Text
				newKeyboard = parsed.InlineKeyboard
			}
		}
	} else {
		errMsg := strings.TrimSpace(stderr.String())
		if errMsg != "" {
			lines := strings.Split(errMsg, "\n")
			errMsg = lines[len(lines)-1]
		} else {
			errMsg = err.Error()
		}
		errMsg = redact.RedactSensitive(errMsg)
		if runes := []rune(errMsg); len(runes) > 80 {
			errMsg = string(runes[:80])
		}
		label = fmt.Sprintf("❌ %s gagal: %s", verb, errMsg)
		log.Printf("daily-assistant callback failed: verb=%s task=%s err=%s", verb, taskID, redact.RedactSensitive(err.Error()))
	}

	_ = h.sender.AnswerCallbackQuery(ctx, cb.ID, label, false)
	if !success || cb.Message == nil {
		return
	}

	chatID := strconv.FormatInt(cb.Message.Chat.ID, 10)
	if newText != "" {
		markup := any(map[string]any{"inline_keyboard": [][]any{}})
		if len(newKeyboard) > 0 {
			markup = map[string]any{"inline_keyboard": newKeyboard}
		}
		_ = h.sender.EditMessageRaw(ctx, chatID, cb.Message.MessageID, newText, "HTML", markup)
		return
	}

	userDisplay := cb.From.FirstName
	if userDisplay == "" {
		userDisplay = "User"
	}
	updated := fmt.Sprintf("%s\n\n— %s oleh %s", cb.Message.Text, label, userDisplay)
	_ = h.sender.EditMessageRaw(ctx, chatID, cb.Message.MessageID, updated, "", map[string]any{"inline_keyboard": [][]any{}})
}
