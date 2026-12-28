package state

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"sync"
)

// ErrNotFound is returned when a requested session or record does not exist.
var ErrNotFound = errors.New("record not found")

const currentStateVersion = 1

type topicState struct {
	Enabled    *bool  `json:"enabled,omitempty"`
	Model      string `json:"model,omitempty"`
	ProjectDir string `json:"project_dir,omitempty"`
	Reasoning  *bool  `json:"reasoning,omitempty"`
}

type jobRecord struct {
	Key    string `json:"key"`
	Status string `json:"status"`
}

type stateData struct {
	Version     int                   `json:"version"`
	Topics      map[string]topicState `json:"topics,omitempty"`
	TopicTitles map[string]string     `json:"topic_titles,omitempty"`
	Sessions    map[string][]string   `json:"sessions,omitempty"`
	Active      map[string]string     `json:"active,omitempty"`
	KV          map[string]string     `json:"kv,omitempty"`
	Processed   []string              `json:"processed,omitempty"`
	Jobs        []jobRecord           `json:"jobs,omitempty"`
}

// Store persists lightweight Telegram-to-AGY bridge state in an atomic JSON file.
// Actual conversation transcripts and workspace memory stay inside AGY's own storage.
type Store struct {
	mu           sync.Mutex
	path         string
	data         stateData
	processedSet map[string]struct{}
	jobIndex     map[string]int
}

func topicKey(user, chat, thread string) string {
	return user + "\x00" + chat + "\x00" + thread
}

func chatThreadKey(chat, thread string) string {
	return chat + "\x00" + thread
}

func msgKey(chat, message string) string {
	return chat + "\x00" + message
}

// Open loads an existing JSON state file at path or initializes an empty one.
func Open(path string) (*Store, error) {
	if dir := filepath.Dir(path); dir != "" && dir != "." {
		if err := os.MkdirAll(dir, 0o700); err != nil {
			return nil, fmt.Errorf("create state dir: %w", err)
		}
	}

	s := &Store{
		path: path,
		data: stateData{
			Version:     currentStateVersion,
			Topics:      make(map[string]topicState),
			TopicTitles: make(map[string]string),
			Sessions:    make(map[string][]string),
			Active:      make(map[string]string),
			KV:          make(map[string]string),
		},
		processedSet: make(map[string]struct{}),
		jobIndex:     make(map[string]int),
	}

	raw, err := os.ReadFile(path)
	if err != nil {
		if !os.IsNotExist(err) {
			return nil, fmt.Errorf("read state file: %w", err)
		}
		if err := s.saveLocked(); err != nil {
			return nil, err
		}
		return s, nil
	}

	trimmed := bytes.TrimSpace(raw)
	if len(trimmed) > 0 {
		if err := json.Unmarshal(trimmed, &s.data); err != nil {
			return nil, fmt.Errorf("parse state json: %w", err)
		}
	}
	s.ensureMapsLocked()
	s.rebuildIndexesLocked()
	return s, nil
}

func (s *Store) ensureMapsLocked() {
	if s.data.Version == 0 {
		s.data.Version = currentStateVersion
	}
	if s.data.Topics == nil {
		s.data.Topics = make(map[string]topicState)
	}
	if s.data.TopicTitles == nil {
		s.data.TopicTitles = make(map[string]string)
	}
	if s.data.Sessions == nil {
		s.data.Sessions = make(map[string][]string)
	}
	if s.data.Active == nil {
		s.data.Active = make(map[string]string)
	}
	if s.data.KV == nil {
		s.data.KV = make(map[string]string)
	}
}

func (s *Store) rebuildIndexesLocked() {
	s.processedSet = make(map[string]struct{}, len(s.data.Processed))
	for _, k := range s.data.Processed {
		s.processedSet[k] = struct{}{}
	}
	s.jobIndex = make(map[string]int, len(s.data.Jobs))
	for i, j := range s.data.Jobs {
		s.jobIndex[j.Key] = i
	}
}

func (s *Store) saveLocked() error {
	s.ensureMapsLocked()
	payload, err := json.MarshalIndent(&s.data, "", "  ")
	if err != nil {
		return fmt.Errorf("marshal state json: %w", err)
	}
	payload = append(payload, '\n')

	dir := filepath.Dir(s.path)
	tmp, err := os.CreateTemp(dir, ".state-*.tmp")
	if err != nil {
		return fmt.Errorf("create temp state: %w", err)
	}
	tmpPath := tmp.Name()
	cleanup := func() {
		_ = tmp.Close()
		_ = os.Remove(tmpPath)
	}
	if _, err := tmp.Write(payload); err != nil {
		cleanup()
		return fmt.Errorf("write temp state: %w", err)
	}
	_ = tmp.Chmod(0o600)
	if err := tmp.Sync(); err != nil {
		cleanup()
		return fmt.Errorf("sync temp state: %w", err)
	}
	if err := tmp.Close(); err != nil {
		_ = os.Remove(tmpPath)
		return fmt.Errorf("close temp state: %w", err)
	}
	if err := os.Rename(tmpPath, s.path); err != nil {
		_ = os.Remove(tmpPath)
		return fmt.Errorf("rename state json: %w", err)
	}
	_ = os.Chmod(s.path, 0o600)
	return nil
}

// Close flushes and releases the store handle cleanly.
func (s *Store) Close() error {
	return nil
}

func (s *Store) SetEnabled(user, chat, thread string, enabled bool) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	k := topicKey(user, chat, thread)
	ts := s.data.Topics[k]
	v := enabled
	ts.Enabled = &v
	s.data.Topics[k] = ts
	return s.saveLocked()
}

func (s *Store) IsEnabled(user, chat, thread string) (bool, error) {
	return s.IsEnabledDefault(user, chat, thread, false)
}

func (s *Store) IsEnabledDefault(user, chat, thread string, def bool) (bool, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	ts, ok := s.data.Topics[topicKey(user, chat, thread)]
	if !ok || ts.Enabled == nil {
		return def, nil
	}
	return *ts.Enabled, nil
}

func (s *Store) SetReasoning(user, chat, thread string, enabled *bool) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	k := topicKey(user, chat, thread)
	ts := s.data.Topics[k]
	if enabled == nil {
		ts.Reasoning = nil
	} else {
		v := *enabled
		ts.Reasoning = &v
	}
	s.data.Topics[k] = ts
	return s.saveLocked()
}

func (s *Store) IsReasoningDefault(user, chat, thread string, def bool) (bool, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	ts, ok := s.data.Topics[topicKey(user, chat, thread)]
	if !ok || ts.Reasoning == nil {
		return def, nil
	}
	return *ts.Reasoning, nil
}

func (s *Store) SetModel(user, chat, thread string, model *string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	k := topicKey(user, chat, thread)
	ts := s.data.Topics[k]
	if model != nil {
		ts.Model = *model
	} else {
		ts.Model = ""
	}
	s.data.Topics[k] = ts
	return s.saveLocked()
}

func (s *Store) GetModel(user, chat, thread string) (string, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.data.Topics[topicKey(user, chat, thread)].Model, nil
}

func (s *Store) SetProjectDir(user, chat, thread, dir string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	k := topicKey(user, chat, thread)
	ts := s.data.Topics[k]
	ts.ProjectDir = dir
	s.data.Topics[k] = ts
	return s.saveLocked()
}

func (s *Store) GetProjectDir(user, chat, thread string) (string, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.data.Topics[topicKey(user, chat, thread)].ProjectDir, nil
}

func (s *Store) SetTopicTitle(chat, thread, title string) error {
	if title == "" {
		return nil
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	k := chatThreadKey(chat, thread)
	if s.data.TopicTitles[k] == title {
		return nil
	}
	s.data.TopicTitles[k] = title
	return s.saveLocked()
}

func (s *Store) GetTopicTitle(chat, thread string) (string, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.data.TopicTitles[chatThreadKey(chat, thread)], nil
}

func (s *Store) ClaimMessage(chat, message string) (bool, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	k := msgKey(chat, message)
	if _, exists := s.processedSet[k]; exists {
		return false, nil
	}
	s.processedSet[k] = struct{}{}
	s.data.Processed = append(s.data.Processed, k)
	if len(s.data.Processed) > 12000 {
		s.trimProcessedLocked(10000)
	}
	if err := s.saveLocked(); err != nil {
		return false, err
	}
	return true, nil
}

func (s *Store) StartJob(chat, message string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	k := msgKey(chat, message)
	if _, exists := s.processedSet[k]; !exists {
		s.processedSet[k] = struct{}{}
		s.data.Processed = append(s.data.Processed, k)
	}
	if idx, ok := s.jobIndex[k]; ok {
		s.data.Jobs[idx].Status = "running"
	} else {
		s.jobIndex[k] = len(s.data.Jobs)
		s.data.Jobs = append(s.data.Jobs, jobRecord{Key: k, Status: "running"})
	}
	return s.saveLocked()
}

func (s *Store) FinishJob(chat, message, status string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	k := msgKey(chat, message)
	idx, ok := s.jobIndex[k]
	if !ok {
		return nil
	}
	if s.data.Jobs[idx].Status == status {
		return nil
	}
	s.data.Jobs[idx].Status = status
	return s.saveLocked()
}

func (s *Store) MarkInterrupted() (int64, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	var n int64
	for i := range s.data.Jobs {
		if s.data.Jobs[i].Status == "running" {
			s.data.Jobs[i].Status = "interrupted"
			n++
		}
	}
	if n > 0 {
		if err := s.saveLocked(); err != nil {
			return 0, err
		}
	}
	return n, nil
}

func (s *Store) InterruptedCount() (int64, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	var n int64
	for _, j := range s.data.Jobs {
		if j.Status == "interrupted" {
			n++
		}
	}
	return n, nil
}

func (s *Store) Record(user, chat, thread, conversation string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	k := topicKey(user, chat, thread)
	existing := s.data.Sessions[k]
	found := false
	for _, cid := range existing {
		if cid == conversation {
			found = true
			break
		}
	}
	if !found {
		s.data.Sessions[k] = append(existing, conversation)
	}
	s.data.Active[k] = conversation
	return s.saveLocked()
}

func (s *Store) Current(user, chat, thread string) (string, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.data.Active[topicKey(user, chat, thread)], nil
}

func (s *Store) ClearCurrent(user, chat, thread string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	k := topicKey(user, chat, thread)
	if _, ok := s.data.Active[k]; !ok {
		return nil
	}
	delete(s.data.Active, k)
	return s.saveLocked()
}

func (s *Store) Sessions(user, chat, thread string) ([]string, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	list := s.data.Sessions[topicKey(user, chat, thread)]
	if len(list) == 0 {
		return nil, nil
	}
	out := make([]string, len(list))
	for i := range list {
		out[i] = list[len(list)-1-i]
	}
	return out, nil
}

func (s *Store) Resume(user, chat, thread, conversation string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	k := topicKey(user, chat, thread)
	found := false
	for _, cid := range s.data.Sessions[k] {
		if cid == conversation {
			found = true
			break
		}
	}
	if !found {
		return ErrNotFound
	}
	s.data.Active[k] = conversation
	return s.saveLocked()
}

func (s *Store) GetKV(key string) (string, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.data.KV[key], nil
}

func (s *Store) SetKV(key, val string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if cur, ok := s.data.KV[key]; ok && cur == val {
		return nil
	}
	s.data.KV[key] = val
	return s.saveLocked()
}

func (s *Store) trimProcessedLocked(keep int) int64 {
	if len(s.data.Processed) <= keep {
		return 0
	}
	drop := len(s.data.Processed) - keep
	s.data.Processed = append([]string(nil), s.data.Processed[drop:]...)
	s.processedSet = make(map[string]struct{}, len(s.data.Processed))
	for _, k := range s.data.Processed {
		s.processedSet[k] = struct{}{}
	}
	return int64(drop)
}

// PruneOldRows trims oldest `processed` and non-running `jobs` records beyond `keep`
// entries so state.json stays compact over months.
func (s *Store) PruneOldRows(keep int) (int64, error) {
	if keep <= 0 {
		return 0, nil
	}
	s.mu.Lock()
	defer s.mu.Unlock()

	total := s.trimProcessedLocked(keep)

	var nonRunningCount int
	for _, j := range s.data.Jobs {
		if j.Status != "running" {
			nonRunningCount++
		}
	}
	if nonRunningCount > keep {
		toDrop := nonRunningCount - keep
		kept := make([]jobRecord, 0, len(s.data.Jobs)-toDrop)
		var dropped int64
		for _, j := range s.data.Jobs {
			if j.Status != "running" && int(dropped) < toDrop {
				dropped++
				continue
			}
			kept = append(kept, j)
		}
		s.data.Jobs = kept
		s.jobIndex = make(map[string]int, len(kept))
		for i, j := range kept {
			s.jobIndex[j.Key] = i
		}
		total += dropped
	}

	if total > 0 {
		if err := s.saveLocked(); err != nil {
			return total, err
		}
	}
	return total, nil
}
