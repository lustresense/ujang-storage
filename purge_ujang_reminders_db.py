#!/usr/bin/env python3
"""
Safely purge reminder / Notion / daily-assistant conversation history from Ujang's Hermes state.db.
Defaults to --dry-run. Always stop hermes-gateway before running --execute.
"""

import argparse
import os
import shutil
import sqlite3
import sys
from datetime import datetime

KEYWORDS = [
    "daily-assistant",
    "da-morning",
    "da-evening",
    "da-task-reminders",
    "notion-poll",
    "notion_task",
    "notion-task",
    "reminder-scheduling-ux",
    "reminder_freelance_tree",
    "briefing 08.30",
    "evening-review",
    "pending_checkin",
    "laporan-progres",
]


def get_tables_and_fts(conn):
    cur = conn.execute(
        "SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    )
    normal_tables = []
    fts_tables = []
    fts_shadow_prefixes = set()
    rows = cur.fetchall()
    for name, sql in rows:
        sql_l = (sql or "").lower()
        if "using fts5" in sql_l or "using fts4" in sql_l:
            fts_tables.append(name)
            fts_shadow_prefixes.add(name + "_")
    for name, sql in rows:
        if name in fts_tables:
            continue
        if any(name.startswith(p) for p in fts_shadow_prefixes):
            continue
        normal_tables.append(name)
    return normal_tables, fts_tables


def get_text_columns(conn, table):
    cur = conn.execute(f'PRAGMA table_info("{table}")')
    cols = []
    for _, name, col_type, *_ in cur.fetchall():
        t = (col_type or "").upper()
        if not t or "CHAR" in t or "TEXT" in t or "CLOB" in t or "JSON" in t:
            cols.append(name)
    return cols


def build_where(cols):
    clauses = []
    params = []
    for col in cols:
        for kw in KEYWORDS:
            clauses.append(f'LOWER(COALESCE("{col}", \'\')) LIKE ?')
            params.append(f"%{kw.lower()}%")
    return " OR ".join(clauses), params


def main():
    parser = argparse.ArgumentParser(description="Purge reminder/Notion history from Ujang state.db")
    parser.add_argument(
        "--db",
        default=os.path.expanduser("~/.hermes/state.db"),
        help="Path to Hermes state.db (default: ~/.hermes/state.db)",
    )
    parser.add_argument("--dry-run", action="store_true", help="Count matching rows without modifying DB")
    parser.add_argument("--execute", action="store_true", help="Actually delete rows, rebuild FTS5, and VACUUM")
    parser.add_argument("--skip-backup", action="store_true", help="Skip creating a .bak copy before --execute")
    args = parser.parse_args()

    if not args.dry_run and not args.execute:
        args.dry_run = True

    if not os.path.isfile(args.db):
        print(f"[ERROR] Database not found: {args.db}", file=sys.stderr)
        sys.exit(1)

    if args.execute and not args.skip_backup:
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        bak = f"{args.db}.pre-purge-{ts}.bak"
        print(f"[Backup] Copying {args.db} -> {bak} ...")
        shutil.copy2(args.db, bak)

    conn = sqlite3.connect(args.db)
    try:
        tables, fts_tables = get_tables_and_fts(conn)
        print(f"[Inspect] Found {len(tables)} tables, {len(fts_tables)} FTS tables: {fts_tables}")

        total_matched = 0
        plan = []
        for tbl in tables:
            text_cols = get_text_columns(conn, tbl)
            if not text_cols:
                continue
            where_sql, params = build_where(text_cols)
            cnt = conn.execute(f'SELECT COUNT(*) FROM "{tbl}" WHERE {where_sql}', params).fetchone()[0]
            if cnt > 0:
                print(f"  - Table {tbl}: {cnt} matching row(s)")
                total_matched += cnt
                plan.append((tbl, where_sql, params, cnt))

        if total_matched == 0:
            print("[Result] No matching reminder/Notion rows found.")
            return

        if args.dry_run and not args.execute:
            print(f"\n[DRY-RUN] Would delete {total_matched} row(s) across {len(plan)} table(s).")
            print("Re-run with --execute (after stopping hermes-gateway) to apply.")
            return

        print(f"\n[Execute] Deleting {total_matched} row(s)...")
        with conn:
            for tbl, where_sql, params, _ in plan:
                conn.execute(f'DELETE FROM "{tbl}" WHERE {where_sql}', params)

        for fts in fts_tables:
            print(f"[Execute] Rebuilding FTS index: {fts}")
            try:
                conn.execute(f'INSERT INTO "{fts}"("{fts}") VALUES(\'rebuild\')')
                conn.commit()
            except sqlite3.OperationalError as exc:
                print(f"  [WARN] Could not rebuild {fts}: {exc}")

        print("[Execute] Running VACUUM (this may take a moment on large DBs)...")
        conn.execute("VACUUM")
        print("[Done] Ujang state.db cleaned and compacted successfully.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
