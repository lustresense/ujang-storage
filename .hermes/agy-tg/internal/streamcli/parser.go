package streamcli

import (
	"encoding/json"
	"fmt"
	"strings"

	"agy-tg/internal/redact"
)

// EventKind identifies parsed events from `agy --output-format stream-json`.
type EventKind int

const (
	EventNone EventKind = iota
	EventInit
	EventProgress
	EventDelta
	EventThinking
	EventStepDone
	EventResult
)

// ParsedEvent represents one NDJSON line emitted by `agy --output-format stream-json`.
type ParsedEvent struct {
	Kind EventKind

	ConversationID string

	// Progress / Step fields
	StepIndex       int
	StepType        string
	ItemKind        string // "tool" or "subagent"
	State           string // "ACTIVE" or "ERROR" or "DONE"
	Name            string
	Detail          string
	Text            string
	ThinkingText    string
	ThinkingIsDelta bool
	ThinkingTokens  int
	DurationSec     float64

	// Delta fields
	DeltaText string

	// Result fields
	Status   string
	Response string
	Error    string
}

// Args returns the canonical non-ACP CLI arguments to start a persistent
// stream-json AGY session.
func Args(model, resumeID string) []string {
	args := []string{
		"--dangerously-skip-permissions",
		"--input-format", "stream-json",
		"--output-format", "stream-json",
	}
	if strings.TrimSpace(model) != "" {
		args = append(args, "--model", strings.TrimSpace(model))
	}
	if strings.TrimSpace(resumeID) != "" {
		args = append(args, "--conversation", strings.TrimSpace(resumeID))
	}
	return args
}

func toolEmoji(name string) string {
	switch name {
	case "run_command", "send_command_input", "command_status":
		return "💻"
	case "view_file", "read_file", "read_resource", "list_resources":
		return "📖"
	case "write_to_file", "write_file", "edit_file", "replace_file_content", "multi_replace_file_content", "sed_file":
		return "✏️"
	case "grep_search", "find_by_name", "list_dir":
		return "🔍"
	case "search_web", "read_url_content", "open_browser_url", "browser_subagent":
		return "🌐"
	case "invoke_subagent", "define_subagent", "manage_subagents", "send_message", "swarm", "run_workflow":
		return "🤖"
	default:
		return "⚙️"
	}
}

var detailPriority = []string{
	"toolSummary",
	"CommandLine",
	"Path",
	"TargetFile",
	"AbsolutePath",
	"SearchPath",
	"DirectoryPath",
	"Query",
	"query",
	"Url",
	"url",
	"Description",
	"Prompt",
}

func cleanSingleLine(raw string, limit int) string {
	return redact.CleanSingleLine(raw, limit)
}

func extractToolDetailFromParams(params map[string]any) string {
	if params == nil {
		return ""
	}
	for _, key := range detailPriority {
		if raw, ok := params[key].(string); ok {
			if cleaned := cleanSingleLine(raw, 60); cleaned != "" {
				return cleaned
			}
		}
	}
	return ""
}

func asInt(v any) int {
	switch n := v.(type) {
	case float64:
		return int(n)
	case int:
		return n
	default:
		return -1
	}
}

// ParseLine parses one NDJSON line emitted by `agy --output-format stream-json`.
func ParseLine(line string) (ParsedEvent, bool) {
	trimmed := strings.TrimSpace(line)
	if trimmed == "" {
		return ParsedEvent{}, false
	}
	var root map[string]any
	if err := json.Unmarshal([]byte(trimmed), &root); err != nil {
		return ParsedEvent{}, false
	}
	eventType, _ := root["event"].(string)
	topConvID, _ := root["conversation_id"].(string)

	switch eventType {
	case "init":
		if topConvID == "" {
			if initObj, ok := root["init"].(map[string]any); ok {
				topConvID, _ = initObj["conversation_id"].(string)
			}
		}
		return ParsedEvent{
			Kind:           EventInit,
			ConversationID: strings.TrimSpace(topConvID),
		}, true

	case "step_update":
		su, _ := root["step_update"].(map[string]any)
		if su == nil {
			return ParsedEvent{}, false
		}
		convID, _ := su["conversation_id"].(string)
		if convID == "" {
			convID = topConvID
		}
		stepType, _ := su["step_type"].(string)
		stateRaw, _ := su["state"].(string)
		stateUpper := strings.ToUpper(strings.TrimSpace(stateRaw))
		stepIdx := asInt(su["step_index"])
		durSec, _ := su["duration_seconds"].(float64)
		thinkToks := 0
		if usageObj, ok := su["usage"].(map[string]any); ok {
			if tt := asInt(usageObj["thinking_tokens"]); tt > 0 {
				thinkToks = tt
			}
		}

		// Handle explicit reasoning/thinking updates when emitted directly.
		if td, _ := su["thinking_delta"].(string); td != "" {
			return ParsedEvent{
				Kind:            EventThinking,
				ConversationID:  strings.TrimSpace(convID),
				StepIndex:       stepIdx,
				StepType:        stepType,
				ThinkingText:    td,
				ThinkingIsDelta: true,
			}, true
		}
		if th, _ := su["thinking"].(string); strings.TrimSpace(th) != "" {
			return ParsedEvent{
				Kind:           EventThinking,
				ConversationID: strings.TrimSpace(convID),
				StepIndex:      stepIdx,
				StepType:       stepType,
				ThinkingText:   strings.TrimSpace(th),
			}, true
		}

		switch stepType {
		case "thinking", "thought", "agent_thought":
			txt, _ := su["text"].(string)
			if txt == "" {
				txt, _ = su["text_delta"].(string)
				if txt != "" {
					return ParsedEvent{
						Kind:            EventThinking,
						ConversationID:  strings.TrimSpace(convID),
						StepIndex:       stepIdx,
						StepType:        stepType,
						ThinkingText:    txt,
						ThinkingIsDelta: true,
					}, true
				}
			}
			if strings.TrimSpace(txt) != "" {
				return ParsedEvent{
					Kind:           EventThinking,
					ConversationID: strings.TrimSpace(convID),
					StepIndex:      stepIdx,
					StepType:       stepType,
					ThinkingText:   strings.TrimSpace(txt),
				}, true
			}
			return ParsedEvent{}, false

		case "agent_response":
			delta, _ := su["text_delta"].(string)
			if delta != "" {
				return ParsedEvent{
					Kind:           EventDelta,
					ConversationID: strings.TrimSpace(convID),
					StepIndex:      stepIdx,
					StepType:       stepType,
					State:          stateUpper,
					DeltaText:      delta,
					ThinkingTokens: thinkToks,
					DurationSec:    durSec,
				}, true
			}
			if stateUpper == "DONE" {
				return ParsedEvent{
					Kind:           EventStepDone,
					ConversationID: strings.TrimSpace(convID),
					StepIndex:      stepIdx,
					StepType:       stepType,
					State:          stateUpper,
					ThinkingTokens: thinkToks,
					DurationSec:    durSec,
				}, true
			}
			return ParsedEvent{}, false

		case "tool", "subagent":
			isErr := stateUpper == "ERROR" || stateUpper == "FAILED" || stateUpper == "CANCELED" || stateUpper == "CANCELLED"
			isActive := stateUpper == "ACTIVE" || stateUpper == "RUNNING" || stateUpper == "PENDING"
			if !isActive && !isErr {
				return ParsedEvent{}, false
			}

			toolInfo, _ := su["tool_info"].(map[string]any)
			rawName, _ := su["tool_name"].(string)
			if rawName == "" && toolInfo != nil {
				rawName, _ = toolInfo["name"].(string)
			}
			if rawName == "" {
				if stepType == "subagent" {
					rawName = "subagent"
				} else {
					rawName = "tool"
				}
			}
			name := cleanSingleLine(rawName, 48)

			var params map[string]any
			if toolInfo != nil {
				params, _ = toolInfo["parameters"].(map[string]any)
			}
			detail := extractToolDetailFromParams(params)
			if detail == "" && toolInfo != nil {
				if errMsg, ok := toolInfo["error"].(string); ok {
					detail = cleanSingleLine(errMsg, 60)
				}
			}
			if detail == "" {
				if errMsg, ok := su["error"].(string); ok {
					detail = cleanSingleLine(errMsg, 60)
				}
			}

			itemKind := "tool"
			icon := toolEmoji(name)
			if stepType == "subagent" {
				itemKind = "subagent"
				icon = "🤖"
			}

			var normState, text string
			if isErr {
				normState = "ERROR"
				if detail == "" {
					text = fmt.Sprintf("❌ %s gagal", name)
				} else {
					text = fmt.Sprintf("❌ %s gagal: \"%s\"", name, detail)
				}
			} else {
				normState = "ACTIVE"
				if detail == "" {
					text = fmt.Sprintf("%s %s", icon, name)
				} else {
					text = fmt.Sprintf("%s %s: \"%s\"", icon, name, detail)
				}
			}

			return ParsedEvent{
				Kind:           EventProgress,
				ConversationID: strings.TrimSpace(convID),
				StepIndex:      stepIdx,
				ItemKind:       itemKind,
				State:          normState,
				Name:           name,
				Detail:         detail,
				Text:           text,
			}, true
		default:
			return ParsedEvent{}, false
		}

	case "result":
		resObj, _ := root["result"].(map[string]any)
		convID := topConvID
		var status, response, errStr string
		if resObj != nil {
			if cid, ok := resObj["conversation_id"].(string); ok && cid != "" {
				convID = cid
			}
			status, _ = resObj["status"].(string)
			response, _ = resObj["response"].(string)
			errStr, _ = resObj["error"].(string)
		}
		return ParsedEvent{
			Kind:           EventResult,
			ConversationID: strings.TrimSpace(convID),
			Status:         strings.ToUpper(strings.TrimSpace(status)),
			Response:       response,
			Error:          strings.TrimSpace(errStr),
		}, true

	default:
		return ParsedEvent{}, false
	}
}
