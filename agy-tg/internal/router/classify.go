package router

// Classify maps (chatID, threadID) to the canonical project/topic label,
// matching agy-telegram-router/src/lib.rs 1:1 while supporting custom allowlisted chats.
func Classify(chat, thread string, allowedChats map[string]struct{}) (string, bool) {
	if thread == "" || !allDigits(thread) {
		return "", false
	}
	switch chat {
	case "-1004325835124":
		switch thread {
		case "1":
			return "settings-watchdog", true
		case "2":
			return "sketchbook-universe", true
		case "5":
			return "canopi-desktop", true
		case "8":
			return "khatmine", true
		case "1874":
			return "dalang", true
		case "3865":
			return "lumabar-open", true
		default:
			return "projects-topic", true
		}
	case "-1004421355449":
		return "ujang-daily", true
	case "-5327996327":
		return "projects-legacy", true
	case "931592129":
		return "owner-dm", true
	default:
		if allowedChats != nil {
			if _, ok := allowedChats[chat]; ok {
				return "custom-chat", true
			}
		}
		return "", false
	}
}

func allDigits(s string) bool {
	for i := 0; i < len(s); i++ {
		if s[i] < '0' || s[i] > '9' {
			return false
		}
	}
	return len(s) > 0
}
