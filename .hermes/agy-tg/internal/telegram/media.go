package telegram

import (
	"fmt"
	"log"
	"net/url"
	"os"
	"path/filepath"
	"regexp"
	"strings"
)

var mediaLineRe = regexp.MustCompile(`^\s*MEDIA:(.+?)\s*$`)

var allowedAttachExts = map[string]struct{}{
	".md": {}, ".txt": {}, ".zip": {}, ".json": {}, ".yaml": {}, ".yml": {},
	".pdf": {}, ".png": {}, ".jpg": {}, ".jpeg": {}, ".webp": {}, ".log": {},
	".csv": {}, ".mp4": {}, ".gif": {}, ".tar": {}, ".gz": {},
	".docx": {}, ".xlsx": {}, ".pptx": {},
	".webm": {}, ".mp3": {}, ".ogg": {}, ".wav": {},
	".html": {}, ".svg": {},
}

// InboundMedia describes one downloadable attachment extracted from a Message.
type InboundMedia struct {
	FileID   string
	FileName string
	MimeType string
	FileSize int64
}

// ExtractAllInboundMedia returns all attachments on a message (including coalesced media-group items).
func ExtractAllInboundMedia(msg *Message) []InboundMedia {
	if msg == nil {
		return nil
	}
	if len(msg.ExtraMedia) > 0 {
		out := make([]InboundMedia, 0, len(msg.ExtraMedia))
		for _, item := range msg.ExtraMedia {
			if item.FileID != "" {
				out = append(out, item)
			}
		}
		if len(out) > 0 {
			return out
		}
	}
	if one, ok := ExtractInboundMedia(msg); ok {
		return []InboundMedia{one}
	}
	return nil
}

// ExtractInboundMedia pulls the primary media descriptor from a Telegram message.
func ExtractInboundMedia(msg *Message) (InboundMedia, bool) {
	if msg == nil {
		return InboundMedia{}, false
	}
	if msg.Document != nil && msg.Document.FileID != "" {
		name := msg.Document.FileName
		if name == "" {
			name = "document.bin"
		}
		return InboundMedia{
			FileID:   msg.Document.FileID,
			FileName: name,
			MimeType: msg.Document.MimeType,
			FileSize: msg.Document.FileSize,
		}, true
	}
	if len(msg.Photo) > 0 {
		best := msg.Photo[len(msg.Photo)-1]
		if best.FileID != "" {
			return InboundMedia{
				FileID:   best.FileID,
				FileName: "photo.jpg",
				MimeType: "image/jpeg",
				FileSize: best.FileSize,
			}, true
		}
	}
	if msg.Voice != nil && msg.Voice.FileID != "" {
		return InboundMedia{
			FileID:   msg.Voice.FileID,
			FileName: "voice.ogg",
			MimeType: firstOr(msg.Voice.MimeType, "audio/ogg"),
			FileSize: msg.Voice.FileSize,
		}, true
	}
	if msg.Audio != nil && msg.Audio.FileID != "" {
		return InboundMedia{
			FileID:   msg.Audio.FileID,
			FileName: firstOr(msg.Audio.FileName, "audio.mp3"),
			MimeType: firstOr(msg.Audio.MimeType, "audio/mpeg"),
			FileSize: msg.Audio.FileSize,
		}, true
	}
	if msg.Video != nil && msg.Video.FileID != "" {
		return InboundMedia{
			FileID:   msg.Video.FileID,
			FileName: firstOr(msg.Video.FileName, "video.mp4"),
			MimeType: firstOr(msg.Video.MimeType, "video/mp4"),
			FileSize: msg.Video.FileSize,
		}, true
	}
	if msg.Animation != nil && msg.Animation.FileID != "" {
		return InboundMedia{
			FileID:   msg.Animation.FileID,
			FileName: firstOr(msg.Animation.FileName, "animation.mp4"),
			MimeType: firstOr(msg.Animation.MimeType, "video/mp4"),
			FileSize: msg.Animation.FileSize,
		}, true
	}
	if msg.VideoNote != nil && msg.VideoNote.FileID != "" {
		return InboundMedia{
			FileID:   msg.VideoNote.FileID,
			FileName: "videonote.mp4",
			MimeType: "video/mp4",
			FileSize: msg.VideoNote.FileSize,
		}, true
	}
	return InboundMedia{}, false
}

// SanitizeFilename produces a safe single-component filename for cache storage.
func SanitizeFilename(name string) string {
	base := filepath.Base(strings.TrimSpace(name))
	if base == "" || base == "." || base == "/" {
		return "attachment.bin"
	}
	var b strings.Builder
	for _, r := range base {
		switch {
		case (r >= 'a' && r <= 'z') || (r >= 'A' && r <= 'Z') || (r >= '0' && r <= '9') || r == '.' || r == '-' || r == '_':
			b.WriteRune(r)
		default:
			b.WriteByte('_')
		}
	}
	out := strings.Trim(b.String(), ".")
	if out == "" {
		return "attachment.bin"
	}
	if len(out) > 120 {
		ext := filepath.Ext(out)
		if len(ext) > 16 {
			ext = ""
		}
		out = out[:120-len(ext)] + ext
	}
	return out
}

// ExtractOutboundAttachments parses standalone `MEDIA:/path/to/file` or `MEDIA:~/...` lines,
// enforcing symlink resolution inside safeRoot, extension allowlist, and maxBytes.
func ExtractOutboundAttachments(text, safeRoot string, maxBytes int64) (string, []string) {
	homeDir := strings.TrimSpace(os.Getenv("HOME"))
	if homeDir == "" {
		if h, err := os.UserHomeDir(); err == nil && strings.TrimSpace(h) != "" {
			homeDir = strings.TrimSpace(h)
		}
	}
	if homeDir == "" {
		homeDir = filepath.Dir(filepath.Dir(filepath.Clean(safeRoot)))
	}
	return ExtractOutboundAttachmentsWithHome(text, safeRoot, homeDir, maxBytes)
}

// ExtractOutboundAttachmentsWithHome resolves `MEDIA:~/` relative to homeDir before
// validating strict containment inside safeRoot.
func ExtractOutboundAttachmentsWithHome(text, safeRoot, homeDir string, maxBytes int64) (string, []string) {
	if text == "" {
		return "", nil
	}
	resolvedRoot, err := filepath.EvalSymlinks(safeRoot)
	if err != nil {
		resolvedRoot = filepath.Clean(safeRoot)
	}
	resolvedRoot = filepath.Clean(resolvedRoot)

	var attachments []string
	seen := make(map[string]struct{})
	var kept []string

	for _, line := range strings.Split(text, "\n") {
		m := mediaLineRe.FindStringSubmatch(line)
		if len(m) == 2 {
			candidate := expandMediaPath(strings.TrimSpace(m[1]), homeDir)
			if candidate != "" {
				if safe, reason := validateSafeAttachment(candidate, resolvedRoot, maxBytes); reason == "" {
					if _, dup := seen[safe]; !dup {
						seen[safe] = struct{}{}
						attachments = append(attachments, safe)
					}
					continue
				} else {
					log.Printf("outbound MEDIA ignored (%s): %s", filepath.Base(candidate), reason)
				}
			}
		}
		kept = append(kept, line)
	}
	return strings.TrimSpace(strings.Join(kept, "\n")), attachments
}

func isASCIILetter(b byte) bool {
	return (b >= 'A' && b <= 'Z') || (b >= 'a' && b <= 'z')
}

func expandMediaPath(rawPath, homeDir string) string {
	if len(rawPath) >= 7 && strings.EqualFold(rawPath[:7], "file://") {
		p := rawPath[len("file://"):]
		if unesc, err := url.PathUnescape(p); err == nil {
			p = unesc
		}
		if len(p) >= 3 && p[0] == '/' && isASCIILetter(p[1]) && p[2] == ':' {
			return filepath.FromSlash(p[1:])
		}
		if len(p) >= 2 && isASCIILetter(p[0]) && p[1] == ':' {
			return filepath.FromSlash(p)
		}
		if strings.HasPrefix(p, "/") {
			return p
		}
	}
	if strings.HasPrefix(rawPath, "/") || filepath.IsAbs(rawPath) {
		return rawPath
	}
	if (strings.HasPrefix(rawPath, "~/") || strings.HasPrefix(rawPath, `~\`)) && homeDir != "" {
		return filepath.Join(homeDir, filepath.FromSlash(rawPath[2:]))
	}
	return ""
}

func validateSafeAttachment(rawPath, resolvedRoot string, maxBytes int64) (string, string) {
	resolved, err := filepath.EvalSymlinks(rawPath)
	if err != nil {
		return "", "not_found"
	}
	resolved = filepath.Clean(resolved)

	rel, err := filepath.Rel(resolvedRoot, resolved)
	if err != nil || rel == "." || strings.HasPrefix(rel, "..") || filepath.IsAbs(rel) {
		return "", "outside_cache_root"
	}
	info, err := os.Stat(resolved)
	if err != nil || !info.Mode().IsRegular() {
		return "", "not_regular_file"
	}
	if maxBytes > 0 && info.Size() > maxBytes {
		return "", "exceeds_max_bytes"
	}
	ext := strings.ToLower(filepath.Ext(resolved))
	if _, ok := allowedAttachExts[ext]; !ok {
		return "", "ext_not_allowed"
	}
	return resolved, ""
}

// FormatInboundAttachmentLine builds the prompt marker for a cached inbound file.
func FormatInboundAttachmentLine(absPath, mimeType string) string {
	if mimeType != "" {
		return fmt.Sprintf("[Attachment cached at: %s (%s)]", absPath, mimeType)
	}
	return fmt.Sprintf("[Attachment cached at: %s]", absPath)
}

func firstOr(v, def string) string {
	if strings.TrimSpace(v) != "" {
		return v
	}
	return def
}
