package fallback

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"
)

func TestNineRouterFallback(t *testing.T) {
	if c := NewClient("pause", "http://127.0.0.1:1", "m", "k", ""); c != nil {
		t.Fatal("pause mode should disable fallback client")
	}

	hermesDir := t.TempDir()
	_ = os.WriteFile(filepath.Join(hermesDir, "SOUL.md"), []byte("UJANG_SOUL"), 0o600)

	var seenAuth string
	var seenMsgs int
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		seenAuth = r.Header.Get("Authorization")
		var req struct {
			Messages []chatMessage `json:"messages"`
		}
		_ = json.NewDecoder(r.Body).Decode(&req)
		seenMsgs = len(req.Messages)
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"choices":[{"message":{"content":"HALO_9ROUTER"}}]}`))
	}))
	defer srv.Close()

	cli := NewClient("ninerouter", srv.URL, "advisor-or-reviewer", "test-key", hermesDir)
	if cli == nil {
		t.Fatal("expected non-nil client")
	}

	got, err := cli.Complete(context.Background(), "topic-1", "halo 1")
	if err != nil || got != "HALO_9ROUTER" {
		t.Fatalf("Complete 1: got=%q err=%v", got, err)
	}
	if seenAuth != "Bearer test-key" || seenMsgs != 2 {
		t.Fatalf("unexpected auth/msgs: auth=%q msgs=%d", seenAuth, seenMsgs)
	}

	// Second call should include prior user+assistant turn (4 messages total)
	_, err = cli.Complete(context.Background(), "topic-1", "halo 2")
	if err != nil || seenMsgs != 4 {
		t.Fatalf("Complete 2: msgs=%d err=%v", seenMsgs, err)
	}

	cli.ResetTopic("topic-1")
	_, err = cli.Complete(context.Background(), "topic-1", "halo 3")
	if err != nil || seenMsgs != 2 {
		t.Fatalf("Complete after reset: msgs=%d err=%v", seenMsgs, err)
	}
	if !strings.Contains(cli.buildSystemPrompt(), "UJANG_SOUL") {
		t.Fatal("system prompt missing SOUL.md")
	}

	// Regression P2-3: concurrent Complete calls on the same topic must not lose history entries
	slowSrv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		time.Sleep(25 * time.Millisecond)
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"choices":[{"message":{"content":"CONC_OK"}}]}`))
	}))
	defer slowSrv.Close()
	c2 := NewClient("ninerouter", slowSrv.URL, "advisor-or-reviewer", "k", hermesDir)
	var wg sync.WaitGroup
	for i := 0; i < 2; i++ {
		wg.Add(1)
		go func(idx int) {
			defer wg.Done()
			_, _ = c2.Complete(context.Background(), "t-conc", "msg")
		}(i)
	}
	wg.Wait()
	c2.mu.Lock()
	hLen := len(c2.history["t-conc"])
	c2.mu.Unlock()
	if hLen != 4 {
		t.Fatalf("expected 4 history entries (2 pairs) after concurrent calls, got %d", hLen)
	}
}
