package router

import (
	"context"
	"fmt"
	"path/filepath"
	"strconv"
	"strings"

	"agy-tg/internal/telegram"
)

// RegisterBotCommands populates Telegram's `/` command autocomplete menu in serve mode.
func RegisterBotCommands(ctx context.Context, cli *telegram.Client) {
	if cli == nil {
		return
	}
	_ = cli.SetMyCommands(ctx, []telegram.BotCommand{
		{Command: "menu", Description: "Panel kontrol & tombol cepat AGY"},
		{Command: "status", Description: "Cek project, folder, sesi & model"},
		{Command: "project", Description: "Pilih folder project untuk thread ini"},
		{Command: "new", Description: "Mulai sesi AGY baru"},
		{Command: "stop", Description: "Hentikan proses AGY yang berjalan"},
		{Command: "sessions", Description: "Daftar & resume sesi tersimpan"},
		{Command: "model", Description: "Ganti model AGY"},
		{Command: "usage", Description: "Cek kuota AGY live realtime"},
		{Command: "reasoning", Description: "Toggle reasoning saat tool call"},
		{Command: "help", Description: "Daftar lengkap perintah"},
	})
}

func (d *Dispatcher) sendWithOptionalMarkup(ctx context.Context, chat, thread, text string, markup any) {
	if ms, ok := d.sender.(telegram.MarkupSender); ok && markup != nil {
		_, _ = ms.SendMessageWithMarkup(ctx, chat, thread, text, false, true, markup)
		return
	}
	_, _ = d.sender.SendMessage(ctx, chat, thread, text, false, true)
}

func (d *Dispatcher) editOrSendWithMarkup(ctx context.Context, chat, thread string, msgID int64, text string, markup any) {
	if msgID > 0 {
		if ms, ok := d.sender.(telegram.MarkupSender); ok {
			if err := ms.EditMessageWithMarkup(ctx, chat, msgID, text, false, markup); err == nil {
				return
			}
		} else if markup == nil {
			if err := d.sender.EditMessage(ctx, chat, msgID, text, false); err == nil {
				return
			}
		}
	}
	d.sendWithOptionalMarkup(ctx, chat, thread, text, markup)
}

func (d *Dispatcher) formatStatusText(project, workDir, key, user, chat, thread string) string {
	enabled, _ := d.store.IsEnabledDefault(user, chat, thread, d.cfg.DefaultStickyOn)
	current, _ := d.store.Current(user, chat, thread)
	if current == "" {
		current = "(belum ada)"
	}
	model, _ := d.store.GetModel(user, chat, thread)
	if model == "" {
		model = "default"
	}
	reasoning, _ := d.store.IsReasoningDefault(user, chat, thread, d.cfg.DefaultReasoning)
	busy := d.isTopicBusy(key)
	warm := d.hasWarmSession(key)
	procState := "idle"
	if busy {
		procState = "sedang berjalan"
	} else if warm {
		procState = "idle (stream-json siap)"
	}
	modeLabel := "OFF"
	if enabled {
		modeLabel = "ON"
	}
	reasonLabel := "OFF"
	if reasoning {
		reasonLabel = "ON"
	}
	return fmt.Sprintf(
		"Proyek/Topik: %s\nFolder: %s\nMode sticky: %s\nReasoning live: %s\nSesi aktif: %s\nModel: %s\nProses: %s",
		project, workDir, modeLabel, reasonLabel, current, model, procState,
	)
}

func (d *Dispatcher) dashboardMarkup(user, chat, thread string) telegram.InlineKeyboardMarkup {
	reasonOn, _ := d.store.IsReasoningDefault(user, chat, thread, d.cfg.DefaultReasoning)
	reasonBtn := "💭 Reasoning: OFF"
	if reasonOn {
		reasonBtn = "💭 Reasoning: ON"
	}
	return telegram.InlineKeyboardMarkup{
		InlineKeyboard: [][]telegram.InlineKeyboardButton{
			{
				{Text: "🆕 New", CallbackData: "agy:new"},
				{Text: "🛑 Stop", CallbackData: "agy:stop"},
			},
			{
				{Text: "📁 Project", CallbackData: "agy:project"},
				{Text: "📚 Sessions", CallbackData: "agy:sessions"},
			},
			{
				{Text: "🧠 Model", CallbackData: "agy:model"},
				{Text: "📈 Usage", CallbackData: "agy:usage"},
			},
			{
				{Text: reasonBtn, CallbackData: "agy:reason"},
				{Text: "🔄 Refresh", CallbackData: "agy:menu"},
			},
		},
	}
}

func shortConvID(id string) string {
	r := []rune(strings.TrimSpace(id))
	if len(r) <= 12 {
		return string(r)
	}
	return string(r[:8]) + "…"
}

func (d *Dispatcher) buildSessionsView(project, user, chat, thread string) (string, telegram.InlineKeyboardMarkup) {
	interrupted, _ := d.store.InterruptedCount()
	sessions, _ := d.store.Sessions(user, chat, thread)
	cur, _ := d.store.Current(user, chat, thread)

	text := fmt.Sprintf(
		"Proyek: %s\n%s\nPekerjaan terputus: %d (tidak dijalankan ulang).",
		project, d.formatSessionList(user, chat, thread), interrupted,
	)

	var rows [][]telegram.InlineKeyboardButton
	var curRow []telegram.InlineKeyboardButton
	limit := len(sessions)
	if limit > 8 {
		limit = 8
	}
	for i := 0; i < limit; i++ {
		prefix := "▶️"
		if sessions[i] == cur {
			prefix = "✅"
		}
		btn := telegram.InlineKeyboardButton{
			Text:         fmt.Sprintf("%s #%d %s", prefix, i+1, shortConvID(sessions[i])),
			CallbackData: fmt.Sprintf("agy:resume:%d", i+1),
		}
		curRow = append(curRow, btn)
		if len(curRow) == 2 {
			rows = append(rows, curRow)
			curRow = nil
		}
	}
	if len(curRow) > 0 {
		rows = append(rows, curRow)
	}
	rows = append(rows, []telegram.InlineKeyboardButton{
		{Text: "🆕 Sesi Baru", CallbackData: "agy:new"},
		{Text: "⬅️ Menu", CallbackData: "agy:menu"},
	})
	return text, telegram.InlineKeyboardMarkup{InlineKeyboard: rows}
}

func (d *Dispatcher) buildModelView(user, chat, thread string) (string, telegram.InlineKeyboardMarkup) {
	cur, _ := d.store.GetModel(user, chat, thread)
	if cur == "" {
		cur = "default"
	}
	text := fmt.Sprintf("Model AGY saat ini: %s\nPilih model cepat atau kirim /model <alias>:", cur)
	markup := telegram.InlineKeyboardMarkup{
		InlineKeyboard: [][]telegram.InlineKeyboardButton{
			{
				{Text: "Sonnet High", CallbackData: "agy:mset:sonnet high"},
				{Text: "Opus High", CallbackData: "agy:mset:opus high"},
			},
			{
				{Text: "GPT-5.4", CallbackData: "agy:mset:gpt-5.4"},
				{Text: "Hydrogen", CallbackData: "agy:mset:hydrogen high"},
			},
			{
				{Text: "♻️ Default", CallbackData: "agy:mset:default"},
				{Text: "📋 List CLI", CallbackData: "agy:mlist"},
			},
			{
				{Text: "⬅️ Menu", CallbackData: "agy:menu"},
			},
		},
	}
	return text, markup
}

func (d *Dispatcher) buildProjectView(key, project, workDir string) (string, telegram.InlineKeyboardMarkup) {
	cands := ListCandidateProjects(d.cfg, 10)
	d.mu.Lock()
	if d.uiProjCache == nil {
		d.uiProjCache = make(map[string][]ProjectCandidate)
	}
	d.uiProjCache[key] = cands
	d.mu.Unlock()

	var b strings.Builder
	fmt.Fprintf(&b, "Project aktif: %s\nFolder kerja AGY: %s\n", project, workDir)
	if len(cands) > 0 {
		b.WriteString("\nPilih cepat folder di bawah atau kirim /cd <path>:")
	} else {
		b.WriteString("\nKirim /cd <path_folder> (atau atur AGY_TG_PROJECTS_DIR) untuk mengikat thread ini ke folder repo khusus.")
	}

	var rows [][]telegram.InlineKeyboardButton
	var curRow []telegram.InlineKeyboardButton
	cleanActive := filepath.Clean(workDir)
	for i, c := range cands {
		prefix := "📁"
		if filepath.Clean(c.Path) == cleanActive {
			prefix = "✅"
		}
		curRow = append(curRow, telegram.InlineKeyboardButton{
			Text:         fmt.Sprintf("%s %s", prefix, c.Name),
			CallbackData: fmt.Sprintf("agy:pset:%d", i+1),
		})
		if len(curRow) == 2 {
			rows = append(rows, curRow)
			curRow = nil
		}
	}
	if len(curRow) > 0 {
		rows = append(rows, curRow)
	}
	rows = append(rows, []telegram.InlineKeyboardButton{
		{Text: "🏠 Reset Home", CallbackData: "agy:preset"},
		{Text: "⬅️ Menu", CallbackData: "agy:menu"},
	})
	return b.String(), telegram.InlineKeyboardMarkup{InlineKeyboard: rows}
}

// HandleCallback processes interactive inline keyboard callbacks (`agy:...`).
func (d *Dispatcher) HandleCallback(ctx context.Context, cb *telegram.CallbackQuery) {
	if cb == nil || cb.From == nil || cb.Message == nil {
		return
	}
	cbText := cb.Data
	if strings.TrimSpace(cbText) == "" {
		cbText = "callback"
	}
	if !telegram.Authorized(&telegram.Message{
		From: cb.From,
		Chat: cb.Message.Chat,
		Text: cbText,
	}, d.cfg.OwnerID, d.cfg.AllowedChats) {
		_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "Unauthorized", true)
		return
	}

	user := strconv.FormatInt(cb.From.ID, 10)
	chat := strconv.FormatInt(cb.Message.Chat.ID, 10)
	thread := telegram.NormalizeThread(cb.Message)
	msgID := cb.Message.MessageID
	key := fmt.Sprintf("%s:%s:%s", user, chat, thread)

	baseLabel, _ := Classify(chat, thread, d.cfg.AllowedChats)
	if baseLabel == "" {
		baseLabel = "custom-chat"
	}
	project, workDir := ResolveTopicWorkDir(d.store, d.cfg, user, chat, thread, cb.Message, baseLabel)

	data := strings.TrimSpace(cb.Data)
	switch {
	case data == "agy:menu" || data == "agy:status":
		txt := d.formatStatusText(project, workDir, key, user, chat, thread)
		d.editOrSendWithMarkup(ctx, chat, thread, msgID, txt, d.dashboardMarkup(user, chat, thread))
		_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "", false)

	case data == "agy:stop":
		wasRunning, sess := d.stopTopic(key)
		if sess != nil {
			hadActive := wasRunning || sess.HasActiveTurn()
			sess.StopByUser()
			if hadActive {
				_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "🛑 Sinyal stop dikirim.", false)
			} else {
				_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "Stream AGY dihentikan.", false)
			}
		} else if wasRunning {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "🛑 Sinyal stop dikirim.", false)
		} else {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "Tidak ada proses AGY aktif.", false)
		}

	case data == "agy:new":
		gate := d.topicGate(key)
		if !gate.TryLock() {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "AGY masih berjalan.", true)
			return
		}
		if d.isTopicBusy(key) {
			gate.Unlock()
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "AGY masih berjalan.", true)
			return
		}
		d.dropSession(key)
		if d.fallback != nil {
			d.fallback.ResetTopic(key)
		}
		_ = d.store.ClearCurrent(user, chat, thread)
		gate.Unlock()
		txt := "🆕 Sesi direset. Chat berikutnya akan mulai sesi baru (sesi lama tetap tersimpan).\n\n" +
			d.formatStatusText(project, workDir, key, user, chat, thread)
		d.editOrSendWithMarkup(ctx, chat, thread, msgID, txt, d.dashboardMarkup(user, chat, thread))
		_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "Sesi baru siap.", false)

	case data == "agy:sessions":
		txt, markup := d.buildSessionsView(project, user, chat, thread)
		d.editOrSendWithMarkup(ctx, chat, thread, msgID, txt, markup)
		_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "", false)

	case strings.HasPrefix(data, "agy:resume:"):
		idxStr := strings.TrimPrefix(data, "agy:resume:")
		idx, err := strconv.Atoi(idxStr)
		sessions, _ := d.store.Sessions(user, chat, thread)
		if err != nil || idx < 1 || idx > len(sessions) {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "Sesi tidak ditemukan.", true)
			return
		}
		gate := d.topicGate(key)
		if !gate.TryLock() {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "AGY masih berjalan.", true)
			return
		}
		if d.isTopicBusy(key) {
			gate.Unlock()
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "AGY masih berjalan.", true)
			return
		}
		chosen := sessions[idx-1]
		if rErr := d.store.Resume(user, chat, thread, chosen); rErr != nil {
			gate.Unlock()
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "Gagal memilih sesi.", true)
			return
		}
		d.dropSession(key)
		gate.Unlock()
		txt, markup := d.buildSessionsView(project, user, chat, thread)
		d.editOrSendWithMarkup(ctx, chat, thread, msgID, txt, markup)
		_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "Sesi aktif: "+shortConvID(chosen), false)
	case data == "agy:model":
		txt, markup := d.buildModelView(user, chat, thread)
		d.editOrSendWithMarkup(ctx, chat, thread, msgID, txt, markup)
		_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "", false)

	case data == "agy:mlist":
		listTxt, err := ListModels(ctx, d.cfg.AgyBinary, workDir)
		if err != nil {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, err.Error(), true)
			return
		}
		_, markup := d.buildModelView(user, chat, thread)
		d.editOrSendWithMarkup(ctx, chat, thread, msgID, listTxt, markup)
		_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "", false)

	case strings.HasPrefix(data, "agy:mset:"):
		arg := strings.TrimPrefix(data, "agy:mset:")
		gate := d.topicGate(key)
		if !gate.TryLock() {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "AGY masih berjalan.", true)
			return
		}
		defer gate.Unlock()
		if d.isTopicBusy(key) {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "AGY masih berjalan.", true)
			return
		}
		resolved, _, err := ResolveModelWithMeta(arg)
		if err != nil {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, err.Error(), true)
			return
		}
		d.dropSession(key)
		if err := d.store.SetModel(user, chat, thread, resolved); err != nil {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "Gagal ganti model.", true)
			return
		}
		txt, markup := d.buildModelView(user, chat, thread)
		d.editOrSendWithMarkup(ctx, chat, thread, msgID, txt, markup)
		_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "Model diperbarui.", false)

	case data == "agy:project":
		txt, markup := d.buildProjectView(key, project, workDir)
		d.editOrSendWithMarkup(ctx, chat, thread, msgID, txt, markup)
		_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "", false)

	case data == "agy:preset":
		gate := d.topicGate(key)
		if !gate.TryLock() {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "AGY masih berjalan.", true)
			return
		}
		defer gate.Unlock()
		if d.isTopicBusy(key) {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "AGY masih berjalan.", true)
			return
		}
		d.dropSession(key)
		_ = d.store.SetProjectDir(user, chat, thread, "")
		project, workDir = ResolveTopicWorkDir(d.store, d.cfg, user, chat, thread, cb.Message, baseLabel)
		txt, markup := d.buildProjectView(key, project, workDir)
		d.editOrSendWithMarkup(ctx, chat, thread, msgID, txt, markup)
		_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "Folder dikembalikan ke Home.", false)

	case strings.HasPrefix(data, "agy:pset:"):
		idxStr := strings.TrimPrefix(data, "agy:pset:")
		idx, err := strconv.Atoi(idxStr)
		d.mu.Lock()
		cands := d.uiProjCache[key]
		d.mu.Unlock()
		if len(cands) == 0 {
			cands = ListCandidateProjects(d.cfg, 10)
		}
		if err != nil || idx < 1 || idx > len(cands) {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "Daftar project kedaluwarsa; tekan 🔄 Refresh.", true)
			return
		}
		chosen := cands[idx-1]
		gate := d.topicGate(key)
		if !gate.TryLock() {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "AGY masih berjalan.", true)
			return
		}
		defer gate.Unlock()
		if d.isTopicBusy(key) {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "AGY masih berjalan.", true)
			return
		}
		d.dropSession(key)
		_ = d.store.SetProjectDir(user, chat, thread, chosen.Path)
		txt, markup := d.buildProjectView(key, chosen.Name, chosen.Path)
		d.editOrSendWithMarkup(ctx, chat, thread, msgID, txt, markup)
		_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "Folder project diset: "+chosen.Name, false)

	case data == "agy:reason":
		cur, _ := d.store.IsReasoningDefault(user, chat, thread, d.cfg.DefaultReasoning)
		next := !cur
		_ = d.store.SetReasoning(user, chat, thread, &next)
		txt := d.formatStatusText(project, workDir, key, user, chat, thread)
		d.editOrSendWithMarkup(ctx, chat, thread, msgID, txt, d.dashboardMarkup(user, chat, thread))
		if next {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "💭 Reasoning live: ON", false)
		} else {
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "Reasoning live: OFF", false)
		}

	case data == "agy:usage":
		if d.usage != nil {
			handled, txt, err := d.usage.Trigger(ctx, chat, thread, "")
			if err != nil {
				_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, err.Error(), true)
				return
			}
			if !handled && txt != "" {
				_, _ = d.sender.SendMessage(ctx, chat, thread, txt, false, true)
			}
			_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "📈 Usage dibuka.", false)
			return
		}
		_ = d.sender.AnswerCallbackQuery(ctx, cb.ID, "Usage manager tidak aktif.", true)
	}
}
