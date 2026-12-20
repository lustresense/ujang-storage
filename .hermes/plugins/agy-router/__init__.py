"""Telegram ingress for the local AGY router; never calls the Hermes model."""
import asyncio
import json
import logging
import re
import sqlite3
import time
from pathlib import Path

OWNER_ID = '931592129'
ALLOWED_CHATS = {'-1004325835124', '-1004421355449', '-5327996327', '931592129'}
SOCKET = Path.home() / '.hermes/agy-tg/runtime/router.sock'
SAFE_ATTACH_ROOT = (Path.home() / '.hermes/cache').resolve()
ALLOWED_ATTACH_EXTS = {
    '.md', '.txt', '.zip', '.tar', '.gz', '.json', '.yaml', '.yml',
    '.pdf', '.docx', '.pptx', '.xlsx', '.html', '.svg',
    '.png', '.jpg', '.jpeg', '.webp', '.mp4', '.mp3', '.wav', '.ogg',
    '.log', '.csv',
}
MAX_ATTACH_BYTES = 50 * 1024 * 1024
_MEDIA_LINE_RE = re.compile(r'^\s*MEDIA:((?:/|~/|file:///)[^\s]+)\s*$')
_TG_SLASH_CMD_RE = re.compile(r'^/[A-Za-z0-9_]{1,64}(?:@[A-Za-z0-9_]{1,64})?(?:\s|$)')
_AGY_CONTROL_HEADS = frozenset({
    'help', 'on', 'off', 'status', 'new', 'stop', 'sessions', 'resume', 'model', 'usage',
})

PROGRESS_EDIT_INTERVAL = 0.5
PROGRESS_CHAR_LIMIT = 3500
TYPING_INTERVAL = 4.5
log = logging.getLogger(__name__)
_RAW_MEDIA_ATTRS = (
    'document', 'photo', 'video', 'audio', 'voice', 'animation', 'video_note',
)
_tasks = set()


def _norm_thread(val):
    return str(val) if val is not None else '0'


def _raw_norm_thread(raw):
    raw_val = getattr(raw, 'message_thread_id', None)
    if raw_val is not None:
        return str(raw_val)
    chat = getattr(raw, 'chat', None)
    if getattr(chat, 'is_forum', False) is True:
        return '1'
    return '0'


def _strip_bot_mention(text):
    return text.replace('@agentsensebot', '', 1)


def _raw_has_media(raw):
    return any(bool(getattr(raw, attr, None)) for attr in _RAW_MEDIA_ATTRS)


def _first_token_cmd(text):
    first = text.split(None, 1)[0] if text and text.strip() else ''
    return first.split('@', 1)[0].lower()


def _safe_inbound_media_lines(event, safe_root=None):
    urls = getattr(event, 'media_urls', None) or []
    types = getattr(event, 'media_types', None) or []
    root = (safe_root or SAFE_ATTACH_ROOT).resolve()
    lines = []
    for idx, raw_path in enumerate(urls):
        try:
            candidate = Path(str(raw_path)).resolve(strict=True)
            if candidate.is_file() and candidate.is_relative_to(root):
                mime = str(types[idx]) if idx < len(types) and types[idx] else ''
                suffix = f' ({mime})' if mime else ''
                lines.append(f'[Attachment cached at: {candidate}{suffix}]')
        except (OSError, ValueError):
            continue
    return lines


def authorized(event):
    try:
        source, raw = event.source, event.raw_message
        sender = raw.from_user
        platform = getattr(source.platform, 'value', source.platform)
        src_thread = _norm_thread(getattr(source, 'thread_id', None))
        raw_thread = _raw_norm_thread(raw)
        if not (
            platform == 'telegram'
            and str(source.user_id) == OWNER_ID == str(sender.id)
            and not sender.is_bot
            and str(source.chat_id) in ALLOWED_CHATS
            and str(source.chat_id) == str(raw.chat.id)
            and src_thread == raw_thread
            and str(event.message_id) == str(raw.message_id)
            and not getattr(raw, 'sender_chat', None)
            and not getattr(raw, 'forward_origin', None)
            and not getattr(raw, 'forward_date', None)
        ):
            return False
        ev_text = getattr(event, 'text', '') or ''
        raw_text = getattr(raw, 'text', None)
        if raw_text is not None:
            stripped = _strip_bot_mention(raw_text)
            if ev_text.startswith(raw_text) or ev_text.startswith(stripped):
                return True
            if getattr(raw, 'reply_to_message', None) is not None:
                return ev_text.endswith(raw_text) or ev_text.endswith(stripped)
            return False
        if _raw_has_media(raw):
            raw_caption = getattr(raw, 'caption', None)
            if raw_caption is None or not getattr(event, 'media_urls', None):
                return True
            stripped_caption = _strip_bot_mention(raw_caption)
            return raw_caption in ev_text or stripped_caption in ev_text
        return False
    except (AttributeError, TypeError, ValueError):
        return False


def _is_telegram_slash_cmd(text):
    return bool(text and _TG_SLASH_CMD_RE.match(text.strip()))


def matches(event):
    if _first_token_cmd(getattr(event, 'text', '') or '') == '/agy':
        return True
    raw = getattr(event, 'raw_message', None)
    raw_text = getattr(raw, 'text', None) or ''
    if _first_token_cmd(raw_text) == '/agy':
        return True
    raw_caption = getattr(raw, 'caption', None) or ''
    return _first_token_cmd(raw_caption) == '/agy'


def is_topic_mode_enabled(user_id, chat_id, thread_id, db_path=None):
    path = Path(db_path) if db_path is not None else (Path(SOCKET).parent / 'sessions.sqlite')
    if not path.exists():
        return False
    con = None
    try:
        con = sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=0.2)
        row = con.execute(
            'SELECT enabled FROM topics WHERE user=? AND chat=? AND thread=?',
            (str(user_id), str(chat_id), str(thread_id)),
        ).fetchone()
        return bool(row and row[0])
    except sqlite3.Error:
        return False
    finally:
        if con is not None:
            try:
                con.close()
            except sqlite3.Error:
                pass


def _is_safe_attachment(raw_path, safe_root=None):
    try:
        cleaned = str(raw_path).strip()
        if cleaned.startswith('file:///'):
            cleaned = cleaned[len('file://'):]
        if cleaned.startswith('~/'):
            cleaned = str(Path.home() / cleaned[2:])
        root = (safe_root or SAFE_ATTACH_ROOT).resolve()
        candidate = Path(cleaned).resolve(strict=True)
        if not candidate.is_file():
            return None
        if not candidate.is_relative_to(root):
            return None
        if candidate.suffix.lower() not in ALLOWED_ATTACH_EXTS:
            return None
        if candidate.stat().st_size > MAX_ATTACH_BYTES:
            return None
        return candidate
    except (OSError, ValueError):
        return None


def extract_attachments(text, safe_root=None):
    attachments = []
    seen = set()
    kept_lines = []
    for line in (text or '').splitlines():
        m = _MEDIA_LINE_RE.match(line)
        if m:
            safe = _is_safe_attachment(m.group(1), safe_root=safe_root)
            if safe is not None:
                if safe not in seen:
                    seen.add(safe)
                    attachments.append(safe)
                continue
        kept_lines.append(line)
    cleaned = '\n'.join(kept_lines).strip()
    return cleaned, attachments


def _meta(thread, *, notify=False):
    m = {}
    if thread and thread != '0':
        m['thread_id'] = thread
    if notify:
        m['notify'] = True
    return m


async def _send(adapter, chat, thread, text, *, notify=False):
    if not text.strip():
        text = '(AGY tidak memberikan respons teks.)'
    meta = _meta(thread, notify=notify)
    last_result = None
    for start in range(0, len(text), 3000):
        result = await adapter.send(chat, text[start:start + 3000], metadata=meta)
        last_result = result
        if not result.success:
            log.warning('AGY delivery failed: %s', result.error)
            break
    return last_result


async def _send_attachments(adapter, chat, thread, attachments, *, notify=True):
    if not attachments or not hasattr(adapter, 'send_document'):
        return
    meta = _meta(thread, notify=notify)
    for path in attachments:
        try:
            res = await adapter.send_document(
                chat,
                str(path),
                caption=path.name,
                file_name=path.name,
                metadata=meta,
            )
            if not getattr(res, 'success', False):
                log.warning('AGY document delivery failed for %s: %s', path.name, getattr(res, 'error', None))
        except Exception:
            log.exception('AGY document delivery errored for %s', path.name)


async def _typing_loop(adapter, chat, thread):
    meta = _meta(thread)
    try:
        while True:
            try:
                await adapter.send_typing(chat, metadata=meta)
            except Exception:
                pass
            await asyncio.sleep(TYPING_INTERVAL)
    except asyncio.CancelledError:
        return


def _extract_prompt_text(event, explicit):
    raw_event_text = getattr(event, 'text', '') or ''
    raw_msg = getattr(event, 'raw_message', None)
    raw_msg_text = (getattr(raw_msg, 'text', None) or '').strip()
    if explicit:
        # Preserve control subcommands cleanly even when replying to another message
        # (so replying with `/agy stop` never gets wrapped in `[Replying to: ...]`).
        if _first_token_cmd(raw_msg_text) == '/agy':
            raw_parts = raw_msg_text.split(None, 1)
            raw_rest = raw_parts[1].strip() if len(raw_parts) > 1 else ''
            raw_head = raw_rest.split(None, 1)[0].lower() if raw_rest else ''
            if not raw_rest or raw_head in _AGY_CONTROL_HEADS:
                if raw_rest or (not _raw_has_media(raw_msg) and not getattr(raw_msg, 'reply_to_message', None)):
                    return raw_rest
        if _first_token_cmd(raw_event_text) == '/agy':
            parts = raw_event_text.split(None, 1)
            prompt_text = parts[1] if len(parts) > 1 else ''
        else:
            prompt_text = raw_event_text.strip()
            raw_caption = (getattr(raw_msg, 'caption', None) or '').strip()
            if _first_token_cmd(raw_caption) == '/agy':
                cap_parts = raw_caption.split(None, 1)
                cap_rest = cap_parts[1] if len(cap_parts) > 1 else ''
                if prompt_text.endswith(raw_caption):
                    prefix = prompt_text[:-len(raw_caption)].rstrip()
                    prompt_text = (
                        f'{prefix}\n\n{cap_rest}'.strip()
                        if prefix and cap_rest
                        else (prefix or cap_rest)
                    )
            elif _first_token_cmd(raw_msg_text) == '/agy' and prompt_text.endswith(raw_msg_text):
                raw_parts = raw_msg_text.split(None, 1)
                raw_rest = raw_parts[1].strip() if len(raw_parts) > 1 else ''
                prefix = prompt_text[:-len(raw_msg_text)].rstrip()
                prompt_text = (
                    f'{prefix}\n\n{raw_rest}'.strip()
                    if prefix and raw_rest
                    else (prefix or raw_rest)
                )
    else:
        prompt_text = raw_event_text.strip()

    media_lines = _safe_inbound_media_lines(event)
    if media_lines:
        media_block = '\n'.join(media_lines)
        prompt_text = f'{prompt_text}\n\n{media_block}'.strip() if prompt_text else media_block
    return prompt_text


async def _route(event, gateway, *, explicit=True):
    source = event.source
    adapter = gateway.adapters.get(source.platform)
    if adapter is None:
        log.error('AGY Telegram adapter unavailable')
        return
    chat = str(source.chat_id)
    thread = _norm_thread(getattr(source, 'thread_id', None))
    prompt_text = _extract_prompt_text(event, explicit)

    payload = dict(
        platform='telegram',
        user=str(source.user_id),
        chat=chat,
        thread=thread,
        message=str(event.message_id),
        text=prompt_text,
        explicit=explicit,
    )
    can_edit = hasattr(adapter, 'edit_message')
    can_type = hasattr(adapter, 'send_typing')
    meta = _meta(thread)
    meta_notify = _meta(thread, notify=True)

    writer = None
    typing_task = None
    flush_task = None

    progress_msg_id = None
    progress_lines = []
    progress_shown = ''
    last_progress_edit = 0.0
    last_raw_line = None
    repeat_count = 0

    async def stop_typing():
        nonlocal typing_task
        if typing_task is not None:
            typing_task.cancel()
            try:
                await typing_task
            except asyncio.CancelledError:
                pass
            typing_task = None

    async def cancel_flush():
        nonlocal flush_task
        if flush_task is not None:
            flush_task.cancel()
            try:
                await flush_task
            except asyncio.CancelledError:
                pass
            flush_task = None

    async def flush_progress(*, force=False, finalize=False):
        nonlocal progress_msg_id, progress_shown, last_progress_edit, flush_task
        if not can_edit or not progress_lines:
            return
        body = '\n'.join(progress_lines)
        if not body.strip():
            return
        now = time.monotonic()
        if progress_msg_id is None:
            res = await adapter.send(chat, body, metadata=meta)
            if res.success and getattr(res, 'message_id', None):
                progress_msg_id = str(res.message_id)
                progress_shown = body
                last_progress_edit = now
            if can_type:
                try:
                    await adapter.send_typing(chat, metadata=meta)
                except Exception:
                    pass
            return

        if body == progress_shown and not finalize:
            return
        remaining = PROGRESS_EDIT_INTERVAL - (now - last_progress_edit)
        if not force and remaining > 0:
            if flush_task is None or flush_task.done():
                async def _delayed():
                    await asyncio.sleep(remaining)
                    await flush_progress(force=True)
                flush_task = asyncio.create_task(_delayed())
            return

        res = await adapter.edit_message(
            chat,
            progress_msg_id,
            body,
            finalize=finalize,
            metadata=meta,
        )
        if res.success:
            progress_shown = body
            last_progress_edit = time.monotonic()
            if getattr(res, 'message_id', None):
                progress_msg_id = str(res.message_id)
            if not finalize and can_type:
                try:
                    await adapter.send_typing(chat, metadata=meta)
                except Exception:
                    pass

    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_unix_connection(str(SOCKET), limit=2_100_000),
            timeout=3,
        )
        writer.write((json.dumps(payload, ensure_ascii=False) + '\n').encode())
        await writer.drain()
        while True:
            line = await asyncio.wait_for(reader.readline(), timeout=1900)
            if not line:
                break
            response = json.loads(line)
            status = response.get('status')
            if status == 'duplicate':
                break
            if status == 'steered':
                await stop_typing()
                await cancel_flush()
                if can_edit and progress_lines and (progress_msg_id is None or '\n'.join(progress_lines) != progress_shown):
                    await flush_progress(force=True, finalize=True)
                break

            if not can_edit:
                if status in ('progress', 'delta'):
                    continue
                if status == 'done':
                    cleaned, attachments = extract_attachments(str(response.get('text') or ''))
                    if not cleaned and attachments:
                        cleaned = '📎 File terlampir.'
                    await _send(adapter, chat, thread, cleaned)
                    await _send_attachments(adapter, chat, thread, attachments)
                    continue
                await _send(adapter, chat, thread, str(response.get('text') or ''))
                continue

            if status == 'started':
                if can_type and typing_task is None:
                    typing_task = asyncio.create_task(_typing_loop(adapter, chat, thread))

            elif status == 'progress':
                text = str(response.get('text') or '').strip()
                if not text:
                    continue
                if text == last_raw_line and progress_lines:
                    repeat_count += 1
                    progress_lines[-1] = f'{text} (×{repeat_count + 1})'
                else:
                    candidate = '\n'.join(progress_lines + [text])
                    if progress_lines and len(candidate) > PROGRESS_CHAR_LIMIT:
                        await cancel_flush()
                        await flush_progress(force=True, finalize=True)
                        progress_msg_id = None
                        progress_lines = []
                        progress_shown = ''
                    last_raw_line = text
                    repeat_count = 0
                    progress_lines.append(text)
                await flush_progress(force=False)

            elif status == 'delta':
                # Keep chat clean (matches Hermes interim_assistant_messages: false);
                # typing + tool bubble show live activity until final response lands.
                continue

            elif status == 'done':
                await stop_typing()
                await cancel_flush()
                if progress_lines and (progress_msg_id is None or '\n'.join(progress_lines) != progress_shown):
                    await flush_progress(force=True, finalize=True)
                raw_text = str(response.get('text') or '')
                final_text, attachments = extract_attachments(raw_text)
                if not final_text.strip():
                    final_text = '📎 File terlampir.' if attachments else '(AGY tidak memberikan respons teks.)'
                await _send(adapter, chat, thread, final_text, notify=True)
                await _send_attachments(adapter, chat, thread, attachments, notify=True)

            elif status == 'error':
                await stop_typing()
                await cancel_flush()
                if progress_lines and (progress_msg_id is None or '\n'.join(progress_lines) != progress_shown):
                    await flush_progress(force=True, finalize=True)
                err_text = str(response.get('text') or 'AGY gagal.')
                await _send(adapter, chat, thread, err_text, notify=True)

            else:
                await stop_typing()
                await cancel_flush()
                await _send(adapter, chat, thread, str(response.get('text') or ''), notify=True)

    except (OSError, ValueError, asyncio.TimeoutError):
        log.exception('AGY router unavailable')
        await _send(
            adapter,
            chat,
            thread,
            'Router AGY tidak tersedia; perintah tidak dijalankan ulang.',
            notify=True,
        )
    finally:
        await stop_typing()
        await cancel_flush()
        if writer:
            writer.close()
            try:
                await writer.wait_closed()
            except OSError:
                pass


def on_dispatch(*, event, gateway, **kwargs):
    if matches(event):
        if authorized(event):
            try:
                task = asyncio.get_running_loop().create_task(_route(event, gateway, explicit=True))
                _tasks.add(task)
                task.add_done_callback(_tasks.discard)
            except RuntimeError:
                log.error('AGY hook has no running event loop')
        return {'action': 'skip', 'reason': 'agy-router intercepted'}

    text = (getattr(event, 'text', '') or '').strip()
    has_media = bool(getattr(event, 'media_urls', None))
    raw_caption = (getattr(getattr(event, 'raw_message', None), 'caption', None) or '').strip()
    if (not text and not has_media) or (not has_media and _is_telegram_slash_cmd(text)) or _is_telegram_slash_cmd(raw_caption):
        return None
    if authorized(event):
        s = event.source
        if is_topic_mode_enabled(s.user_id, s.chat_id, _norm_thread(getattr(s, 'thread_id', None))):
            try:
                task = asyncio.get_running_loop().create_task(_route(event, gateway, explicit=False))
                _tasks.add(task)
                task.add_done_callback(_tasks.discard)
            except RuntimeError:
                log.error('AGY hook has no running event loop')
            return {'action': 'skip', 'reason': 'agy-router sticky mode'}
    return None


def register(ctx):
    ctx.register_hook('pre_gateway_dispatch', on_dispatch)
