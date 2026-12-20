package telegram

import (
	"strconv"
	"strings"
)

// NormalizeThread maps Telegram's message_thread_id consistently with v0.0.8:
// forum General topic (message_thread_id == 0 on is_forum chat) -> "1",
// non-forum / DM -> "0", otherwise decimal thread ID.
func NormalizeThread(msg *Message) string {
	if msg == nil {
		return "0"
	}
	if msg.MessageThreadID > 0 {
		return strconv.FormatInt(msg.MessageThreadID, 10)
	}
	if msg.Chat.IsForum {
		return "1"
	}
	return "0"
}

// Authorized verifies strict owner-only Telegram ingress:
// non-bot owner user ID, allowlisted chat, non-forwarded, non-sender_chat.
func Authorized(msg *Message, ownerID string, allowedChats map[string]struct{}) bool {
	if msg == nil || msg.From == nil || msg.From.IsBot {
		return false
	}
	if strconv.FormatInt(msg.From.ID, 10) != ownerID {
		return false
	}
	chatID := strconv.FormatInt(msg.Chat.ID, 10)
	if _, ok := allowedChats[chatID]; !ok {
		return false
	}
	if msg.SenderChat != nil {
		return false
	}
	if len(msg.ForwardOrigin) > 0 && string(msg.ForwardOrigin) != "null" {
		return false
	}
	if msg.ForwardDate > 0 {
		return false
	}
	if strings.TrimSpace(msg.Text) != "" || strings.TrimSpace(msg.Caption) != "" || msg.HasMedia() || msg.ForumTopicCreated != nil || msg.ForumTopicEdited != nil {
		return true
	}
	return false
}

// FirstTokenCommand returns the lowercased slash token with @botname stripped.
func FirstTokenCommand(text string) string {
	fields := strings.Fields(text)
	if len(fields) == 0 {
		return ""
	}
	first := fields[0]
	if idx := strings.IndexByte(first, '@'); idx >= 0 {
		first = first[:idx]
	}
	return strings.ToLower(first)
}

// MatchesAgyCommand reports whether text or media caption starts with /agy.
func MatchesAgyCommand(msg *Message) bool {
	if msg == nil {
		return false
	}
	if FirstTokenCommand(msg.Text) == "/agy" {
		return true
	}
	return FirstTokenCommand(msg.Caption) == "/agy"
}

// StripAgyCommand removes the leading /agy (or /agy@botname) token from text.
func StripAgyCommand(text string) string {
	trimmed := strings.TrimSpace(text)
	if trimmed == "" || FirstTokenCommand(trimmed) != "/agy" {
		return trimmed
	}
	idx := strings.IndexAny(trimmed, " \t\r\n")
	if idx < 0 {
		return ""
	}
	return strings.TrimSpace(trimmed[idx+1:])
}

// StripBotMention removes one leading/inline @botUsername mention (case-insensitive) if present.
func StripBotMention(text, botUsername string) string {
	trimmed := strings.TrimPrefix(strings.TrimSpace(botUsername), "@")
	if trimmed == "" {
		return text
	}
	mention := "@" + strings.ToLower(trimmed)
	idx := strings.Index(strings.ToLower(text), mention)
	if idx < 0 {
		return text
	}
	return text[:idx] + text[idx+len(mention):]
}
