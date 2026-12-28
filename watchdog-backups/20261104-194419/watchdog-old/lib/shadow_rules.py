"""Pure early shadow tripwires. Incomplete: never use as enforcement."""
import fnmatch
import os
import re
from pathlib import PurePosixPath

def _path_matches(rel_path, pattern):
    pattern = pattern.strip()
    if not pattern:
        return False
    if fnmatch.fnmatch(rel_path, pattern):
        return True
    if pattern.endswith('/**') and (rel_path == pattern[:-3] or rel_path.startswith(pattern[:-2])):
        return True
    if pattern.endswith('/*') and rel_path.startswith(pattern[:-1]):
        return True
    return False

def evaluate(tool, args, lease):
    if lease.get('state') in ('REVOKING', 'QUIESCED', 'RELEASED', 'QUARANTINED'):
        return {'rule': 'revoked-lease', 'mode': 'shadow', 'message': 'lease revoked'}

    if tool in ('write_file', 'patch'):
        path_arg = str(args.get('path', ''))
        worktree = lease.get('worktree')
        if worktree and path_arg:
            norm_wt = os.path.normpath(worktree)
            if not os.path.isabs(path_arg):
                norm_target = os.path.normpath(os.path.join(norm_wt, path_arg))
            else:
                norm_target = os.path.normpath(path_arg)

            try:
                rel = os.path.relpath(norm_target, norm_wt)
            except ValueError:
                rel = '..'

            if rel == '..' or rel.startswith('../') or os.path.isabs(rel):
                return {'rule': 'scope_write', 'mode': 'shadow', 'message': f'file path outside lease worktree: {path_arg}'}

            readonly_globs = lease.get('readonly_globs') or []
            if isinstance(readonly_globs, str):
                import json
                try: readonly_globs = json.loads(readonly_globs)
                except Exception: readonly_globs = []
            for g in readonly_globs:
                if _path_matches(rel, g):
                    return {'rule': 'scope_write', 'mode': 'shadow', 'message': f'write to readonly file matching {g}: {path_arg}'}

            write_globs = lease.get('write_globs') or []
            if isinstance(write_globs, str):
                import json
                try: write_globs = json.loads(write_globs)
                except Exception: write_globs = []
            if write_globs:
                matched = any(_path_matches(rel, g) for g in write_globs)
                if not matched:
                    return {'rule': 'scope_write', 'mode': 'shadow', 'message': f'write path outside write_globs: {path_arg}'}

    if tool == 'terminal':
        worktree = lease.get('worktree')
        workdir = args.get('workdir')
        if worktree and workdir:
            if not PurePosixPath(workdir).is_absolute() or '..' in PurePosixPath(workdir).parts or not PurePosixPath(workdir).is_relative_to(PurePosixPath(worktree)):
                return {'rule': 'scope_write', 'mode': 'shadow', 'message': 'workdir outside lease (lexical check only)'}
        command = str(args.get('command', ''))
        if re.search(r'\bgit\s+(?:-[^\s]+\s+)*push\b', command):
            return {'rule': 'push_block', 'mode': 'shadow', 'message': 'git push detected'}
        if args.get('persist_on_release') is True:
            return {'rule': 'forbidden_cmd', 'mode': 'shadow', 'message': 'persist_on_release is forbidden'}

    if tool == 'execute_code':
        code = str(args.get('code', ''))
        patterns = [
            (r'\b(os\.system|subprocess\.(?:Popen|run|call|check_call|check_output))\b', 'subprocess execution'),
            (r'\bgit\s+(?:-[^\s]+\s+)*push\b', 'git push'),
            (r'\brequests\.(?:post|put|patch|delete)\b', 'network write via requests')
        ]
        for pat, desc in patterns:
            if re.search(pat, code):
                return {'rule': 'exec_code_scan', 'mode': 'shadow', 'message': f'forbidden pattern in execute_code: {desc}'}

    return None

