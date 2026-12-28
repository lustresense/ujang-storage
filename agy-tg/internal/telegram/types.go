package telegram

import "encoding/json"

// Update represents an incoming Telegram Bot API update.
type Update struct {
	UpdateID      int64          `json:"update_id"`
	Message       *Message       `json:"message,omitempty"`
	CallbackQuery *CallbackQuery `json:"callback_query,omitempty"`
}

// CallbackQuery represents an inline keyboard button press.
type CallbackQuery struct {
	ID      string   `json:"id"`
	From    *User    `json:"from,omitempty"`
	Message *Message `json:"message,omitempty"`
	Data    string   `json:"data,omitempty"`
}

// Message represents a Telegram message (text, media, forum topic, reply).
type Message struct {
	MessageID       int64           `json:"message_id"`
	MessageThreadID int64           `json:"message_thread_id,omitempty"`
	MediaGroupID    string          `json:"media_group_id,omitempty"`
	From            *User           `json:"from,omitempty"`
	SenderChat      *Chat           `json:"sender_chat,omitempty"`
	Chat            Chat            `json:"chat"`
	Date            int64           `json:"date"`
	ForwardOrigin     json.RawMessage  `json:"forward_origin,omitempty"`
	ForwardDate       int64            `json:"forward_date,omitempty"`
	ReplyToMessage    *Message         `json:"reply_to_message,omitempty"`
	ForumTopicCreated *ForumTopicEvent `json:"forum_topic_created,omitempty"`
	ForumTopicEdited  *ForumTopicEvent `json:"forum_topic_edited,omitempty"`
	Text              string           `json:"text,omitempty"`
	Caption           string           `json:"caption,omitempty"`
	Document          *Document        `json:"document,omitempty"`
	Photo             []PhotoSize      `json:"photo,omitempty"`
	Video             *MediaFile       `json:"video,omitempty"`
	Audio             *MediaFile       `json:"audio,omitempty"`
	Voice             *MediaFile       `json:"voice,omitempty"`
	Animation         *MediaFile       `json:"animation,omitempty"`
	VideoNote         *MediaFile       `json:"video_note,omitempty"`
	ExtraMedia        []InboundMedia   `json:"-"`
	ExtraMessageIDs   []int64          `json:"-"`
}

// ForumTopicEvent carries Telegram forum topic creation or rename metadata.
type ForumTopicEvent struct {
	Name string `json:"name,omitempty"`
}

// BotCommand defines one Telegram `/` autocomplete menu entry.
type BotCommand struct {
	Command     string `json:"command"`
	Description string `json:"description"`
}

// InlineKeyboardButton defines a Telegram inline keyboard button.
type InlineKeyboardButton struct {
	Text         string `json:"text"`
	CallbackData string `json:"callback_data,omitempty"`
}

// InlineKeyboardMarkup defines a Telegram inline keyboard reply_markup payload.
type InlineKeyboardMarkup struct {
	InlineKeyboard [][]InlineKeyboardButton `json:"inline_keyboard"`
}

// TopicTitle extracts the Telegram forum topic name from service events or reply headers.
func (m *Message) TopicTitle() string {
	if m == nil {
		return ""
	}
	if m.ForumTopicEdited != nil && m.ForumTopicEdited.Name != "" {
		return m.ForumTopicEdited.Name
	}
	if m.ForumTopicCreated != nil && m.ForumTopicCreated.Name != "" {
		return m.ForumTopicCreated.Name
	}
	if m.ReplyToMessage != nil {
		if m.ReplyToMessage.ForumTopicEdited != nil && m.ReplyToMessage.ForumTopicEdited.Name != "" {
			return m.ReplyToMessage.ForumTopicEdited.Name
		}
		if m.ReplyToMessage.ForumTopicCreated != nil && m.ReplyToMessage.ForumTopicCreated.Name != "" {
			return m.ReplyToMessage.ForumTopicCreated.Name
		}
	}
	return ""
}

type User struct {
	ID        int64  `json:"id"`
	IsBot     bool   `json:"is_bot"`
	FirstName string `json:"first_name,omitempty"`
	Username  string `json:"username,omitempty"`
}

type Chat struct {
	ID      int64  `json:"id"`
	Type    string `json:"type"`
	Title   string `json:"title,omitempty"`
	IsForum bool   `json:"is_forum,omitempty"`
}

type Document struct {
	FileID   string `json:"file_id"`
	FileName string `json:"file_name,omitempty"`
	MimeType string `json:"mime_type,omitempty"`
	FileSize int64  `json:"file_size,omitempty"`
}

type PhotoSize struct {
	FileID   string `json:"file_id"`
	Width    int    `json:"width"`
	Height   int    `json:"height"`
	FileSize int64  `json:"file_size,omitempty"`
}

type MediaFile struct {
	FileID   string `json:"file_id"`
	FileName string `json:"file_name,omitempty"`
	MimeType string `json:"mime_type,omitempty"`
	FileSize int64  `json:"file_size,omitempty"`
}

type FileInfo struct {
	FileID   string `json:"file_id"`
	FileSize int64  `json:"file_size,omitempty"`
	FilePath string `json:"file_path,omitempty"`
}

// HasMedia reports whether the message carries any supported attachment type.
func (m *Message) HasMedia() bool {
	if m == nil {
		return false
	}
	return len(m.ExtraMedia) > 0 ||
		m.Document != nil ||
		len(m.Photo) > 0 ||
		m.Video != nil ||
		m.Audio != nil ||
		m.Voice != nil ||
		m.Animation != nil ||
		m.VideoNote != nil
}
