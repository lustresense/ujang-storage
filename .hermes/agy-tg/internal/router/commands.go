package router

import "strings"

// ActionKind enumerates all AGY router control commands and plain prompts.
type ActionKind int

const (
	ActionHelp ActionKind = iota
	ActionOn
	ActionOff
	ActionStatus
	ActionNew
	ActionStop
	ActionSessions
	ActionResume
	ActionModel
	ActionUsage
	ActionPrompt
	ActionMenu
	ActionProject
	ActionReasoning
)

// Action represents a parsed `/agy`, direct slash command, or plain sticky prompt.
type Action struct {
	Kind   ActionKind
	Arg    string
	HasArg bool
}

const HelpText = "Perintah AGY:\n" +
	"/menu - panel UI tombol cepat AGY\n" +
	"/status - cek project, folder, sesi, model & reasoning\n" +
	"/project [path|default] (atau /cd) - pilih/set folder project untuk thread ini\n" +
	"/new - mulai sesi AGY baru di thread ini\n" +
	"/stop - hentikan proses AGY yang sedang jalan\n" +
	"/sessions - daftar sesi AGY tersimpan (dengan tombol resume)\n" +
	"/resume <nomor|uuid> - lanjutkan sesi lama\n" +
	"/model [alias|list|default] - ganti model (sonnet, opus, gpt, list, default)\n" +
	"/usage [off] - cek kuota AGY realtime (live update 10d)\n" +
	"/reasoning [on|off|default] - tampilkan/sembunyikan alur berpikir & narasi tool call"

// ParseCommand parses the text after `/agy` into an Action,
// resilient to mobile auto-capitalization (e.g. "/agy On", "/agy Stop").
func ParseCommand(raw string) Action {
	text := strings.TrimSpace(raw)
	if text == "" {
		return Action{Kind: ActionHelp}
	}
	lower := strings.ToLower(text)
	switch lower {
	case "help":
		return Action{Kind: ActionHelp}
	case "menu", "start":
		return Action{Kind: ActionMenu}
	case "on":
		return Action{Kind: ActionOn}
	case "off":
		return Action{Kind: ActionOff}
	case "status":
		return Action{Kind: ActionStatus}
	case "new":
		return Action{Kind: ActionNew}
	case "stop":
		return Action{Kind: ActionStop}
	case "sessions":
		return Action{Kind: ActionSessions}
	case "usage":
		return Action{Kind: ActionUsage}
	case "model":
		return Action{Kind: ActionModel, HasArg: false}
	case "resume":
		return Action{Kind: ActionResume, Arg: "", HasArg: false}
	case "project", "cd", "workspace":
		return Action{Kind: ActionProject, HasArg: false}
	case "reasoning", "thinking":
		return Action{Kind: ActionReasoning, HasArg: false}
	}
	if firstEnd := strings.IndexAny(text, " \t\r\n"); firstEnd > 0 {
		head := strings.ToLower(text[:firstEnd])
		rest := strings.TrimSpace(text[firstEnd+1:])
		switch head {
		case "resume":
			return Action{Kind: ActionResume, Arg: rest, HasArg: true}
		case "model":
			return Action{Kind: ActionModel, Arg: rest, HasArg: true}
		case "usage":
			return Action{Kind: ActionUsage, Arg: rest, HasArg: true}
		case "project", "cd", "workspace":
			return Action{Kind: ActionProject, Arg: rest, HasArg: rest != ""}
		case "reasoning", "thinking":
			return Action{Kind: ActionReasoning, Arg: rest, HasArg: rest != ""}
		}
	}
	return Action{Kind: ActionPrompt, Arg: text, HasArg: true}
}

// ParseDirectSlashCommand parses bare standalone Telegram slash commands (e.g. "/new", "/cd C:\proj")
// when DirectSlash is active. Unknown slash commands return (zero, false) so AGY custom skills or
// Unix file paths pass through normally.
func ParseDirectSlashCommand(rawText string) (Action, bool) {
	trimmed := strings.TrimSpace(rawText)
	if !strings.HasPrefix(trimmed, "/") {
		return Action{}, false
	}
	cmd, ok := isTelegramSlashCommand(trimmed)
	if !ok {
		return Action{}, false
	}
	var rest string
	if sp := strings.IndexAny(trimmed, " \t\r\n"); sp > 0 {
		rest = strings.TrimSpace(trimmed[sp+1:])
	}
	switch cmd {
	case "/menu", "/start":
		return Action{Kind: ActionMenu}, true
	case "/help":
		return Action{Kind: ActionHelp}, true
	case "/on":
		return Action{Kind: ActionOn}, true
	case "/off":
		return Action{Kind: ActionOff}, true
	case "/status":
		return Action{Kind: ActionStatus}, true
	case "/new":
		return Action{Kind: ActionNew}, true
	case "/stop":
		return Action{Kind: ActionStop}, true
	case "/sessions":
		return Action{Kind: ActionSessions}, true
	case "/resume":
		return Action{Kind: ActionResume, Arg: rest, HasArg: rest != ""}, true
	case "/model":
		return Action{Kind: ActionModel, Arg: rest, HasArg: rest != ""}, true
	case "/usage":
		return Action{Kind: ActionUsage, Arg: rest, HasArg: rest != ""}, true
	case "/project", "/cd", "/workspace":
		return Action{Kind: ActionProject, Arg: rest, HasArg: rest != ""}, true
	case "/reasoning", "/thinking":
		return Action{Kind: ActionReasoning, Arg: rest, HasArg: rest != ""}, true
	default:
		return Action{}, false
	}
}
