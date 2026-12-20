# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any, Optional

from dlcore import adapter as _base


class HermesAdapter(_base.Adapter):
    name = "hermes"
    spawn_tools = {"delegate_task"}

    def harness_home(self) -> Path:
        env = os.environ.get("HERMES_HOME", "").strip()
        return Path(env).expanduser() if env else Path.home() / ".hermes"

    def default_home(self) -> Path:
        return self.harness_home() / "dalang"

    def session_key(self) -> str:
        try:
            from gateway.session_context import get_session_env  # type: ignore
            return get_session_env("HERMES_SESSION_KEY", "") or ""
        except Exception:
            return ""

    def can_inject(self, ctx: Any) -> bool:
        return ctx is not None and hasattr(ctx, "inject_message")

    def inject(self, ctx: Any, text: str, session_key: str) -> bool:
        return bool(ctx.inject_message(text, role="user", session_key=session_key))

    def spawn_name(self) -> str:
        return "delegate_task"

    def steer_call(self, subagent_id: str, message: str) -> str:
        return f"delegate_task(action='steer', subagent_id='{subagent_id}', message='{message}')"

    def stop_call(self, subagent_id: str) -> str:
        return f"delegate_task(action='stop', subagent_id='{subagent_id}')"

    def owner_cmd(self, sub: str) -> str:
        return f"/dalang {sub}"

    def protected_paths(self) -> list:
        return ["~/.hermes/dalang/**", "~/.hermes/plugins/dalang/**", "~/.hermes/config.yaml",
                "~/.hermes/scripts/dalang_*", "/home/*/.hermes/dalang/**", "/home/*/.hermes/plugins/dalang/**",
                "/home/*/.hermes/config.yaml", "/home/*/.hermes/scripts/dalang_*"]

    def self_protect_suffixes(self) -> tuple:
        return (".hermes/dalang/DISABLED", ".hermes/dalang/policy.json", ".hermes/dalang/dalang.db")

    def self_protect_rx(self) -> str:
        return (r"(\brm\b[^\n;|&]*\.hermes/dalang/(DISABLED|dalang\.db|policy\.json))"
                r"|(\bhermes\b[^\n;|&]*\bplugins\b[^\n;|&]*\b(disable|remove|uninstall)\b[^\n;|&]*\bdalang\b)")

    def protected_services(self) -> list:
        return ["hermes", "hermes-gateway"]

    def restart_hint(self) -> str:
        return "owner ketik /restart di Telegram"

    def default_config(self) -> dict:
        return {"notify": {"po_target": "telegram"}}

    # ---------------------------------------------------------------- papan (Telegram Bot API langsung)
    def _tg_token(self) -> str:
        tok = ""
        try:
            from gateway.config import Platform, load_gateway_config  # type: ignore
            pc = load_gateway_config().platforms.get(Platform.TELEGRAM)
            tok = (getattr(pc, "token", "") or "") if pc else ""
        except Exception:
            tok = ""
        return tok or os.environ.get("TELEGRAM_BOT_TOKEN", "")

    def _tg(self, method: str, payload: dict) -> dict:
        import urllib.request
        from dlcore import policy as _pol
        tok = self._tg_token()
        if not tok:
            return {"ok": False, "description": "token bot Telegram tidak ditemukan"}
        base = ((_pol.load_policy().get("board") or {}).get("api_base") or "https://api.telegram.org").rstrip("/")
        req = urllib.request.Request(f"{base}/bot{tok}/{method}", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return json.loads(r.read().decode() or "{}")
        except Exception as e:
            body = ""
            try:
                body = e.read().decode()[:300]  # type: ignore[attr-defined]
            except Exception:
                pass
            return {"ok": False, "description": (body or type(e).__name__)[:300]}

    @staticmethod
    def _chat(target: dict) -> dict:
        d = {"chat_id": target.get("chat_id")}
        th = str(target.get("thread_id") or "")
        if th and th not in ("0", "1", "None"):
            try:
                d["message_thread_id"] = int(th)
            except ValueError:
                pass
        return d

    def board_supported(self) -> bool:
        return True

    def board_send(self, target: dict, text_html: str) -> str:
        if str(target.get("platform") or "").lower() != "telegram":
            return ""
        r = self._tg("sendMessage", {**self._chat(target), "text": text_html, "parse_mode": "HTML",
                                     "disable_notification": True, "disable_web_page_preview": True})
        return str((r.get("result") or {}).get("message_id") or "") if r.get("ok") else ""

    def board_edit(self, target: dict, msg_id: str, text_html: str) -> bool:
        r = self._tg("editMessageText", {"chat_id": target.get("chat_id"), "message_id": int(msg_id), "text": text_html,
                                         "parse_mode": "HTML", "disable_web_page_preview": True})
        return bool(r.get("ok")) or "message is not modified" in str(r.get("description", ""))

    def board_pin(self, target: dict, msg_id: str) -> bool:
        return bool(self._tg("pinChatMessage", {"chat_id": target.get("chat_id"), "message_id": int(msg_id),
                                                "disable_notification": True}).get("ok"))

    def board_unpin(self, target: dict, msg_id: str) -> bool:
        return bool(self._tg("unpinChatMessage", {"chat_id": target.get("chat_id"),
                                                  "message_id": int(msg_id)}).get("ok"))

    # ---------------------------------------------------------------- instalasi
    def _config_text(self) -> str:
        try:
            return (self.harness_home() / "config.yaml").read_text(encoding="utf-8")
        except Exception:
            return ""

    @staticmethod
    def _yaml_block_has(text: str, key: str, pattern: str) -> bool:
        lines = text.splitlines()
        for i, ln in enumerate(lines):
            if ln.strip() == f"{key}:":
                ind = len(ln) - len(ln.lstrip())
                for nxt in lines[i + 1:]:
                    if not nxt.strip() or nxt.lstrip().startswith("#"):
                        continue
                    if len(nxt) - len(nxt.lstrip()) <= ind:
                        break
                    if re.search(pattern, nxt.strip()):
                        return True
        return False

    def doctor(self, add) -> None:
        from dlcore import policy as pol_mod
        from . import hpy
        plug = self.harness_home() / "plugins" / "dalang" / "plugin.yaml"
        add("plugin_files", "ok" if plug.exists() else "fail", str(plug))
        cfg = self._config_text()
        enabled = bool(re.search(r"(?ms)^plugins:.*?^\s+enabled:\s*(\[[^\]]*\bdalang\b|(\n\s+-\s+.*)*\n\s+-\s+dalang\b)", cfg)) \
            or bool(re.search(r"(?m)^\s*-\s*dalang\s*$", cfg))
        add("plugin_enabled", "ok" if enabled else "fail", "plugins.enabled berisi dalang" if enabled else
            "jalankan: hermes plugins enable dalang")
        inj = self._yaml_block_has(cfg, "dalang", r"allow_gateway_injection:\s*true\b")
        add("gateway_injection", "ok" if inj else "warn",
            "aktif" if inj else "plugins.entries.dalang.allow_gateway_injection belum true (bangun dalang otomatis mati)")
        gm = re.search(r"(?m)^\s*gateway_mode:\s*(\w+)", cfg)
        interim_off = re.search(r"(?m)^\s*interim_assistant_messages:\s*(false|no|off)\b", cfg)
        has_gm = bool(pol_mod.load_config().get("hermes_has_gateway_mode"))
        if has_gm and interim_off and not (gm and gm.group(1) in ("background", "async")):
            add("delegation_mode", "warn", "interim_assistant_messages=false dan delegation.gateway_mode bukan background:"
                " delegasi di Telegram jadi inline (steer/stop hilang). Set delegation.gateway_mode: background")
        else:
            add("delegation_mode", "ok", f"gateway_mode={gm.group(1) if gm else 'auto'}" if has_gm
                else "Hermes ini: delegasi top-level selalu background (steer/stop tersedia)")
        hct = re.search(r"(?m)^\s*hook_callback_timeout:\s*(\d+)", cfg)
        add("hook_timeout", "ok", f"plugins.hook_callback_timeout={hct.group(1) if hct else 'default(30)'}; "
            "dalang juga punya batas internal")
        hargv = hpy.configured_argv()
        add("hermes_cli", "ok" if hargv else "warn",
            " ".join(hargv[:3]) if hargv else "CLI Hermes tidak bisa dijalankan (deadman/uninstall butuh)")

    @staticmethod
    def _run_json(py: str, script: Path, pythonpath: str, hermes_argv: Optional[list] = None) -> dict:
        env = dict(os.environ)
        env.pop("DALANG_HOME", None)
        from dlcore import scope as _sc
        for k in _sc.SESSION_ENV:
            env.pop(k, None)
        if hermes_argv:
            env["DALANG_HERMES_ARGV"] = json.dumps(hermes_argv)
        if pythonpath:
            env["PYTHONPATH"] = pythonpath + os.pathsep + env.get("PYTHONPATH", "")
        try:
            p = subprocess.run([py, str(script)], capture_output=True, text=True, env=env, timeout=900,
                               cwd=str(Path.home()))
        except Exception as e:
            return {"ok": False, "error": f"tidak bisa menjalankan {script.name}: {e!r}"}
        last = (p.stdout.strip().splitlines() or [""])[-1]
        try:
            r = json.loads(last)
            if isinstance(r, dict) and "ok" in r:
                return r
        except Exception:
            pass
        return {"ok": False, "error": f"{script.name} rc={p.returncode} keluaran tidak valid: "
                                      f"{(p.stdout + p.stderr)[-1200:]}"}

    def acceptance(self, selftest: dict) -> Optional[dict]:
        from . import hpy
        res = hpy.resolve()
        py, ppath = res.get("python", ""), res.get("pythonpath", "")
        tests = Path(__file__).resolve().parent.parent / "tests"
        it: dict = {"ok": False, "error": "python Hermes tidak ditemukan; dicoba: " + ", ".join(res.get("tried", []))}
        e2e: dict = {"ok": False, "error": it["error"]}
        if py:
            it = self._run_json(py, tests / "hermes_integration.py", ppath)
            hargv = hpy.configured_argv() or hpy.hermes_argv(py=py, pythonpath=ppath)
            e2e = self._run_json(py, tests / "hermes_e2e_worker.py", ppath, hargv)
        return {"python": py, "pythonpath": ppath, "integration": it, "e2e": e2e}


ADAPTER = HermesAdapter()
