package fallback

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"time"
)

// Client provides lightweight OpenAI-compatible chat completions (e.g. local 9Router)
// for topics in `/agy off` mode without running the 300MB Python Hermes gateway.
type Client struct {
	baseURL   string
	model     string
	apiKey    string
	hermesDir string
	http      *http.Client

	mu      sync.Mutex
	history map[string][]chatMessage
}

type chatMessage struct {
	Role    string `json:"role"`
	Content string `json:"content"`
}

// NewClient creates a fallback LLM client. Returns nil if disabled or missing baseURL/apiKey.
func NewClient(mode, baseURL, model, apiKey, hermesDir string) *Client {
	if strings.ToLower(strings.TrimSpace(mode)) != "ninerouter" {
		return nil
	}
	if strings.TrimSpace(baseURL) == "" || strings.TrimSpace(apiKey) == "" {
		return nil
	}
	if strings.TrimSpace(model) == "" {
		model = "advisor-or-reviewer"
	}
	return &Client{
		baseURL:   strings.TrimRight(baseURL, "/"),
		model:     model,
		apiKey:    apiKey,
		hermesDir: hermesDir,
		http:      &http.Client{Timeout: 120 * time.Second},
		history:   make(map[string][]chatMessage),
	}
}

// ResetTopic clears in-memory fallback history for one topic key.
func (c *Client) ResetTopic(topicKey string) {
	if c == nil {
		return
	}
	c.mu.Lock()
	delete(c.history, topicKey)
	c.mu.Unlock()
}

// Complete sends a prompt to the OpenAI-compatible chat/completions endpoint
// with live SOUL.md, USER.md, and MEMORY.md as system context.
func (c *Client) Complete(ctx context.Context, topicKey, prompt string) (string, error) {
	if c == nil {
		return "", errors.New("fallback client disabled")
	}
	sysPrompt := c.buildSystemPrompt()

	c.mu.Lock()
	prev := append([]chatMessage(nil), c.history[topicKey]...)
	c.mu.Unlock()

	msgs := make([]chatMessage, 0, len(prev)+2)
	if sysPrompt != "" {
		msgs = append(msgs, chatMessage{Role: "system", Content: sysPrompt})
	}
	msgs = append(msgs, prev...)
	msgs = append(msgs, chatMessage{Role: "user", Content: prompt})

	reqBody, err := json.Marshal(map[string]any{
		"model":    c.model,
		"messages": msgs,
		"stream":   false,
	})
	if err != nil {
		return "", err
	}

	req, err := http.NewRequestWithContext(ctx, http.MethodPost, c.baseURL+"/chat/completions", bytes.NewReader(reqBody))
	if err != nil {
		return "", err
	}
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("Authorization", "Bearer "+c.apiKey)

	resp, err := c.http.Do(req)
	if err != nil {
		return "", fmt.Errorf("9Router fallback error: %w", err)
	}
	defer resp.Body.Close()

	body, err := io.ReadAll(io.LimitReader(resp.Body, 4*1024*1024))
	if err != nil {
		return "", err
	}
	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		return "", fmt.Errorf("9Router fallback HTTP %d", resp.StatusCode)
	}

	var parsed struct {
		Choices []struct {
			Message struct {
				Content string `json:"content"`
			} `json:"message"`
		} `json:"choices"`
	}
	if err := json.Unmarshal(body, &parsed); err != nil {
		return "", fmt.Errorf("9Router fallback invalid JSON: %w", err)
	}
	if len(parsed.Choices) == 0 {
		return "", errors.New("9Router fallback returned empty choices")
	}
	reply := strings.TrimSpace(parsed.Choices[0].Message.Content)
	if reply == "" {
		reply = "(Tidak ada respons teks dari fallback model.)"
	}

	c.mu.Lock()
	cur := append([]chatMessage(nil), c.history[topicKey]...)
	updated := append(cur,
		chatMessage{Role: "user", Content: prompt},
		chatMessage{Role: "assistant", Content: reply},
	)
	if len(updated) > 20 {
		updated = updated[len(updated)-20:]
	}
	c.history[topicKey] = updated
	c.mu.Unlock()

	return reply, nil
}

func (c *Client) buildSystemPrompt() string {
	var parts []string
	for _, rel := range []string{"SOUL.md", filepath.Join("memories", "USER.md"), filepath.Join("memories", "MEMORY.md")} {
		data, err := os.ReadFile(filepath.Join(c.hermesDir, rel))
		if err == nil && len(bytes.TrimSpace(data)) > 0 {
			parts = append(parts, fmt.Sprintf("=== %s ===\n%s", rel, string(data)))
		}
	}
	return strings.Join(parts, "\n\n")
}
