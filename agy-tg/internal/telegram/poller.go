package telegram

import (
	"context"
	"fmt"
	"log"
	"strconv"
	"sync"
	"time"
)

// OffsetStore persists Telegram long-poll update offsets across restarts.
type OffsetStore interface {
	GetKV(key string) (string, error)
	SetKV(key, val string) error
}

// UpdateHandler handles a single incoming Telegram message asynchronously.
type UpdateHandler func(ctx context.Context, msg *Message)

// OrderedStarter performs fast deterministic ingress/command/turn-start in order
// and returns an optional done channel representing the remaining async turn work.
type OrderedStarter func(ctx context.Context, msg *Message) <-chan struct{}

// FastStopCheck identifies urgent stop commands that must bypass per-topic ingress queues.
type FastStopCheck func(msg *Message) bool

// CallbackHandler handles an incoming inline keyboard callback query asynchronously.
type CallbackHandler func(ctx context.Context, cb *CallbackQuery)

type mediaGroupEntry struct {
	key       string
	topicKey  string
	msgs      []*Message
	timer     *time.Timer
	firstSeen time.Time
}

type topicQueue struct {
	mu     sync.Mutex
	items  []*Message
	signal chan struct{}
}

func newTopicQueue() *topicQueue {
	return &topicQueue{signal: make(chan struct{}, 1)}
}

func (q *topicQueue) push(msg *Message) {
	q.mu.Lock()
	if len(q.items) >= 512 {
		// Bound per-topic queue memory under extreme bursts without blocking other topics.
		copy(q.items, q.items[1:])
		q.items[len(q.items)-1] = msg
		log.Printf("telegram topicQueue overflow (>512); dropped oldest buffered message")
	} else {
		q.items = append(q.items, msg)
	}
	q.mu.Unlock()
	select {
	case q.signal <- struct{}{}:
	default:
	}
}

func (q *topicQueue) pop() (*Message, bool) {
	q.mu.Lock()
	defer q.mu.Unlock()
	if len(q.items) == 0 {
		return nil, false
	}
	item := q.items[0]
	copy(q.items, q.items[1:])
	q.items[len(q.items)-1] = nil
	q.items = q.items[:len(q.items)-1]
	return item, true
}

// Poller runs long-polling against Telegram's getUpdates endpoint with
// per-topic ingress ordering and media-group album coalescing.
type Poller struct {
	client        *Client
	store         OffsetStore
	timeoutSec    int
	handler       UpdateHandler
	starter       OrderedStarter
	fastStop      FastStopCheck
	cbHandler     CallbackHandler
	coalesceDelay time.Duration
	coalesceMax   time.Duration

	mu          sync.Mutex
	stopping    bool
	topicQueues map[string]*topicQueue
	mediaGroups map[string]*mediaGroupEntry
	wg          sync.WaitGroup
}

const offsetKVKey = "telegram_update_offset"

// NewPoller constructs a Telegram long-poller.
func NewPoller(client *Client, store OffsetStore, timeout time.Duration, handler UpdateHandler, cbHandler CallbackHandler) *Poller {
	sec := int(timeout.Seconds())
	if sec <= 0 {
		sec = 30
	}
	return &Poller{
		client:        client,
		store:         store,
		timeoutSec:    sec,
		handler:       handler,
		cbHandler:     cbHandler,
		coalesceDelay: 650 * time.Millisecond,
		coalesceMax:   2500 * time.Millisecond,
		topicQueues:   make(map[string]*topicQueue),
		mediaGroups:   make(map[string]*mediaGroupEntry),
	}
}

// SetOrderedDispatch configures ordered non-blocking turn start plus fast-stop bypass.
func (p *Poller) SetOrderedDispatch(starter OrderedStarter, fastStop FastStopCheck) {
	p.mu.Lock()
	p.starter = starter
	p.fastStop = fastStop
	p.mu.Unlock()
}

// SetCoalesceWindow overrides the album debounce window (primarily for unit tests).
func (p *Poller) SetCoalesceWindow(delay, maxWait time.Duration) {
	p.mu.Lock()
	if delay > 0 {
		p.coalesceDelay = delay
	}
	if maxWait > 0 {
		p.coalesceMax = maxWait
	}
	p.mu.Unlock()
}

// Run polls Telegram until ctx is cancelled, then drains queues and waits briefly for in-flight handlers.
func (p *Poller) Run(ctx context.Context) error {
	var offset int64
	if p.store != nil {
		if raw, err := p.store.GetKV(offsetKVKey); err == nil && raw != "" {
			if n, err := strconv.ParseInt(raw, 10, 64); err == nil && n > 0 {
				offset = n
			}
		}
	}

	backoff := time.Second
pollLoop:
	for {
		if ctx.Err() != nil {
			break
		}
		updates, err := p.client.GetUpdates(ctx, offset, p.timeoutSec)
		if err != nil {
			if ctx.Err() != nil {
				break
			}
			p.client.CloseIdleConnections()
			log.Printf("telegram getUpdates error: %v (retry in %s)", err, backoff)
			timer := time.NewTimer(backoff)
			select {
			case <-ctx.Done():
				timer.Stop()
				break pollLoop
			case <-timer.C:
			}
			backoff *= 2
			if backoff > 15*time.Second {
				backoff = 15 * time.Second
			}
			continue
		}
		backoff = time.Second

		var maxSeen int64
		for _, upd := range updates {
			if upd.UpdateID >= offset && upd.UpdateID+1 > maxSeen {
				maxSeen = upd.UpdateID + 1
			}
			if upd.CallbackQuery != nil && p.cbHandler != nil {
				cb := upd.CallbackQuery
				p.goWait(func() {
					p.cbHandler(ctx, cb)
				})
			}
			if upd.Message != nil {
				p.enqueueMessage(ctx, upd.Message)
			}
		}
		if maxSeen > offset {
			offset = maxSeen
			if p.store != nil {
				_ = p.store.SetKV(offsetKVKey, strconv.FormatInt(offset, 10))
			}
		}
	}

	p.stopMediaGroups()

	done := make(chan struct{})
	go func() {
		p.wg.Wait()
		close(done)
	}()
	select {
	case <-done:
	case <-time.After(10 * time.Second):
	}
	return ctx.Err()
}

func (p *Poller) goWait(fn func()) {
	p.mu.Lock()
	if p.stopping {
		p.mu.Unlock()
		return
	}
	p.wg.Add(1)
	p.mu.Unlock()
	go func() {
		defer p.wg.Done()
		fn()
	}()
}

func (p *Poller) enqueueMessage(ctx context.Context, msg *Message) {
	if msg == nil {
		return
	}
	p.mu.Lock()
	stopping := p.stopping
	fastStop := p.fastStop
	p.mu.Unlock()
	if stopping {
		return
	}

	if fastStop != nil && fastStop(msg) {
		p.goWait(func() {
			p.dispatchOne(ctx, msg)
		})
		return
	}

	topicKey := fmt.Sprintf("%d:%s", msg.Chat.ID, NormalizeThread(msg))
	if msg.MediaGroupID != "" && msg.HasMedia() {
		p.bufferMediaGroup(ctx, topicKey, msg)
		return
	}
	p.pushToTopicQueue(ctx, topicKey, msg)
}

func (p *Poller) bufferMediaGroup(ctx context.Context, topicKey string, msg *Message) {
	mgKey := topicKey + ":" + msg.MediaGroupID
	p.mu.Lock()
	if p.stopping {
		p.mu.Unlock()
		return
	}

	entry, ok := p.mediaGroups[mgKey]
	if !ok {
		entry = &mediaGroupEntry{
			key:       mgKey,
			topicKey:  topicKey,
			firstSeen: time.Now(),
		}
		p.mediaGroups[mgKey] = entry
	}
	entry.msgs = append(entry.msgs, msg)
	if entry.timer != nil {
		entry.timer.Stop()
	}

	delay := p.coalesceDelay
	elapsed := time.Since(entry.firstSeen)
	if elapsed >= p.coalesceMax {
		delete(p.mediaGroups, mgKey)
		merged := mergeMediaGroup(entry.msgs)
		p.mu.Unlock()
		p.pushToTopicQueue(ctx, topicKey, merged)
		return
	}
	if elapsed+delay > p.coalesceMax {
		delay = p.coalesceMax - elapsed
	}
	entry.timer = time.AfterFunc(delay, func() {
		p.flushMediaGroup(ctx, mgKey)
	})
	p.mu.Unlock()
}

func (p *Poller) flushMediaGroup(ctx context.Context, mgKey string) {
	p.mu.Lock()
	if p.stopping {
		p.mu.Unlock()
		return
	}
	entry, ok := p.mediaGroups[mgKey]
	if ok {
		delete(p.mediaGroups, mgKey)
		if entry.timer != nil {
			entry.timer.Stop()
		}
	}
	p.mu.Unlock()
	if !ok || len(entry.msgs) == 0 {
		return
	}
	p.pushToTopicQueue(ctx, entry.topicKey, mergeMediaGroup(entry.msgs))
}

func (p *Poller) stopMediaGroups() {
	p.mu.Lock()
	p.stopping = true
	for k, e := range p.mediaGroups {
		if e.timer != nil {
			e.timer.Stop()
		}
		delete(p.mediaGroups, k)
	}
	p.mu.Unlock()
}

func mergeMediaGroup(msgs []*Message) *Message {
	if len(msgs) == 1 {
		return msgs[0]
	}
	base := *msgs[0]
	var media []InboundMedia
	var extraIDs []int64
	for i, m := range msgs {
		if im, ok := ExtractInboundMedia(m); ok {
			media = append(media, im)
		}
		if i > 0 {
			extraIDs = append(extraIDs, m.MessageID)
		}
		if base.Caption == "" && m.Caption != "" {
			base.Caption = m.Caption
		}
		if base.Text == "" && m.Text != "" {
			base.Text = m.Text
		}
		if base.ReplyToMessage == nil && m.ReplyToMessage != nil {
			base.ReplyToMessage = m.ReplyToMessage
		}
		if base.ForumTopicCreated == nil && m.ForumTopicCreated != nil {
			base.ForumTopicCreated = m.ForumTopicCreated
		}
		if base.ForumTopicEdited == nil && m.ForumTopicEdited != nil {
			base.ForumTopicEdited = m.ForumTopicEdited
		}
	}
	base.ExtraMedia = media
	base.ExtraMessageIDs = extraIDs
	return &base
}

func (p *Poller) pushToTopicQueue(ctx context.Context, topicKey string, msg *Message) {
	p.mu.Lock()
	if p.stopping {
		p.mu.Unlock()
		return
	}
	q, ok := p.topicQueues[topicKey]
	if !ok {
		q = newTopicQueue()
		p.topicQueues[topicKey] = q
		p.wg.Add(1)
		go func(tq *topicQueue) {
			defer p.wg.Done()
			for {
				item, has := tq.pop()
				if has {
					if ctx.Err() != nil {
						return
					}
					p.dispatchOne(ctx, item)
					continue
				}
				select {
				case <-ctx.Done():
					return
				case <-tq.signal:
				}
			}
		}(q)
	}
	p.mu.Unlock()

	q.push(msg)
}

func (p *Poller) dispatchOne(ctx context.Context, msg *Message) {
	p.mu.Lock()
	starter := p.starter
	handler := p.handler
	p.mu.Unlock()

	if starter != nil {
		if done := starter(ctx, msg); done != nil {
			p.goWait(func() {
				<-done
			})
		}
		return
	}
	if handler != nil {
		handler(ctx, msg)
	}
}
