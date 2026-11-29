"""SQLite decision storage, audit logging, and reversible undo engine for CatalogIQ.

Guarantees thread-safe connections per call, WAL mode, transactional consistency,
dataset/run-scoped decisions, and full state tracking for human-in-the-loop decisions.
"""

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional

from catalogiq.config import get_project_root

DEFAULT_DB_PATH = get_project_root() / "data" / "catalogiq.db"


def get_db_path(custom_path: Optional[Path] = None) -> Path:
    """Return database path, ensuring parent directories exist."""
    path = custom_path or DEFAULT_DB_PATH
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def get_connection(db_path: Optional[Path] = None) -> Generator[sqlite3.Connection, None, None]:
    """Yield a per-call SQLite connection configured with WAL mode and foreign keys."""
    target_path = get_db_path(db_path)
    conn = sqlite3.connect(str(target_path), timeout=10.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        # WAL mode & pragmas
        if str(target_path) != ":memory:":
            conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Optional[Path] = None) -> None:
    """Initialize schema for decisions, audit logs, and merged products."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS decisions (
                group_id TEXT NOT NULL,
                dataset_id TEXT NOT NULL DEFAULT 'default',
                status TEXT NOT NULL,          -- 'approved', 'rejected', 'partial', 'pending'
                decision_type TEXT NOT NULL,   -- 'approve', 'reject', 'split', 'edit'
                canonical_id TEXT,             -- chosen canonical listing_id
                member_ids TEXT NOT NULL,      -- JSON array of listing_ids
                notes TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (dataset_id, group_id)
            );

            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT NOT NULL UNIQUE,
                dataset_id TEXT NOT NULL DEFAULT 'default',
                timestamp TEXT NOT NULL,
                action TEXT NOT NULL,          -- 'APPROVE_GROUP', 'REJECT_GROUP', 'SPLIT_GROUP', 'EDIT_GROUP', 'UNDO_DECISION', 'RESET'
                group_id TEXT NOT NULL,
                actor TEXT NOT NULL,           -- 'human_analyst', 'system_simulation'
                previous_state TEXT,           -- JSON serialized state or null
                new_state TEXT,                -- JSON serialized state
                details TEXT
            );

            CREATE TABLE IF NOT EXISTS merged_products (
                canonical_product_id TEXT PRIMARY KEY,
                group_id TEXT,
                canonical_title TEXT NOT NULL,
                brand TEXT,
                category TEXT,
                gtin TEXT,
                qty_value REAL,
                qty_unit TEXT,
                base_unit TEXT,
                total_qty_base REAL,
                median_price REAL,
                min_price REAL,
                max_price REAL,
                total_units_sold_30d INTEGER,
                member_count INTEGER NOT NULL,
                member_listing_ids TEXT NOT NULL, -- JSON array
                field_provenance TEXT,            -- JSON dict
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_audit_group ON audit_log(group_id);
            CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_log(timestamp);
            CREATE INDEX IF NOT EXISTS idx_decisions_status ON decisions(status);
            """
        )

        # Migration safety: ensure dataset_id exists if opened on legacy db before creating dataset index
        try:
            conn.execute("ALTER TABLE decisions ADD COLUMN dataset_id TEXT DEFAULT 'default';")
        except Exception:
            pass
        try:
            conn.execute("ALTER TABLE audit_log ADD COLUMN dataset_id TEXT DEFAULT 'default';")
        except Exception:
            pass

        try:
            conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_dataset ON audit_log(dataset_id);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_decisions_dataset ON decisions(dataset_id);")
        except Exception:
            pass


def record_decision(
    group_id: str,
    status: str,
    decision_type: str,
    member_ids: List[str],
    canonical_id: Optional[str] = None,
    notes: Optional[str] = None,
    actor: str = "human_analyst",
    dataset_id: str = "default",
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Save an approval, rejection, or edit decision and log to audit trail."""
    init_db(db_path)
    now_iso = datetime.now(timezone.utc).isoformat()
    member_json = json.dumps(member_ids)

    with get_connection(db_path) as conn:
        # 1. Fetch previous state for audit log & undo
        cur = conn.execute(
            """
            SELECT group_id, dataset_id, status, decision_type, canonical_id, member_ids, notes
            FROM decisions WHERE group_id = ? AND dataset_id = ?
            """,
            (group_id, dataset_id),
        )
        row = cur.fetchone()
        prev_state = dict(row) if row else None
        if prev_state and isinstance(prev_state.get("member_ids"), str):
            prev_state["member_ids"] = json.loads(prev_state["member_ids"])

        # 2. Upsert decision scoped to dataset_id
        conn.execute(
            """
            INSERT INTO decisions (
                group_id, dataset_id, status, decision_type, canonical_id,
                member_ids, notes, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(dataset_id, group_id) DO UPDATE SET
                status = excluded.status,
                decision_type = excluded.decision_type,
                canonical_id = excluded.canonical_id,
                member_ids = excluded.member_ids,
                notes = excluded.notes,
                updated_at = excluded.updated_at
            """,
            (
                group_id,
                dataset_id,
                status,
                decision_type,
                canonical_id,
                member_json,
                notes or "",
                now_iso,
                now_iso,
            ),
        )

        new_state = {
            "group_id": group_id,
            "dataset_id": dataset_id,
            "status": status,
            "decision_type": decision_type,
            "canonical_id": canonical_id,
            "member_ids": member_ids,
            "notes": notes or "",
        }

        # 3. Write audit log event
        event_id = str(uuid.uuid4())
        action_map = {
            "approve": "APPROVE_GROUP",
            "reject": "REJECT_GROUP",
            "split": "SPLIT_GROUP",
            "edit": "EDIT_GROUP",
        }
        action = action_map.get(decision_type.lower(), f"{decision_type.upper()}_DECISION")

        conn.execute(
            """
            INSERT INTO audit_log (
                event_id, dataset_id, timestamp, action, group_id,
                actor, previous_state, new_state, details
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event_id,
                dataset_id,
                now_iso,
                action,
                group_id,
                actor,
                json.dumps(prev_state) if prev_state else None,
                json.dumps(new_state),
                f"Action {action} performed on group {group_id} by {actor} in dataset {dataset_id}.",
            ),
        )

    return new_state


def get_decision(
    group_id: str,
    dataset_id: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    """Retrieve decision record for a group, optionally scoped to a dataset."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        if dataset_id:
            cur = conn.execute(
                "SELECT * FROM decisions WHERE group_id = ? AND dataset_id = ?",
                (group_id, dataset_id),
            )
        else:
            cur = conn.execute("SELECT * FROM decisions WHERE group_id = ?", (group_id,))

        row = cur.fetchone()
        if not row:
            return None
        d = dict(row)
        d["member_ids"] = json.loads(d["member_ids"])
        return d


def get_all_decisions(
    dataset_id: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Retrieve all decisions stored in the database, optionally scoped to a dataset."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        if dataset_id:
            cur = conn.execute(
                "SELECT * FROM decisions WHERE dataset_id = ? ORDER BY updated_at DESC",
                (dataset_id,),
            )
        else:
            cur = conn.execute("SELECT * FROM decisions ORDER BY updated_at DESC")

        decisions = []
        for r in cur.fetchall():
            d = dict(r)
            d["member_ids"] = json.loads(d["member_ids"])
            decisions.append(d)
        return decisions


def undo_decision(
    group_id: str,
    dataset_id: Optional[str] = None,
    actor: str = "human_analyst",
    db_path: Optional[Path] = None,
) -> bool:
    """Revert the most recent decision on a group to its previous state.

    Returns True if successfully undone, False if no decision found.
    """
    init_db(db_path)
    now_iso = datetime.now(timezone.utc).isoformat()

    with get_connection(db_path) as conn:
        # Check current decision
        if dataset_id:
            cur = conn.execute(
                "SELECT * FROM decisions WHERE group_id = ? AND dataset_id = ?",
                (group_id, dataset_id),
            )
        else:
            cur = conn.execute("SELECT * FROM decisions WHERE group_id = ?", (group_id,))

        curr_row = cur.fetchone()
        if not curr_row:
            return False

        curr_state = dict(curr_row)
        curr_state["member_ids"] = json.loads(curr_state["member_ids"])
        active_dataset = curr_state.get("dataset_id", dataset_id or "default")

        # Find latest audit log for this group with previous_state
        cur_audit = conn.execute(
            """
            SELECT previous_state FROM audit_log
            WHERE group_id = ? AND dataset_id = ? AND action != 'UNDO_DECISION'
            ORDER BY id DESC LIMIT 1
            """,
            (group_id, active_dataset),
        )
        audit_row = cur_audit.fetchone()

        if audit_row and audit_row["previous_state"]:
            prev = json.loads(audit_row["previous_state"])
            conn.execute(
                """
                UPDATE decisions
                SET status = ?, decision_type = ?, canonical_id = ?, member_ids = ?, notes = ?, updated_at = ?
                WHERE group_id = ? AND dataset_id = ?
                """,
                (
                    prev["status"],
                    prev["decision_type"],
                    prev.get("canonical_id"),
                    json.dumps(prev["member_ids"]),
                    prev.get("notes", ""),
                    now_iso,
                    group_id,
                    active_dataset,
                ),
            )
            reverted_to = prev
        else:
            conn.execute(
                "DELETE FROM decisions WHERE group_id = ? AND dataset_id = ?",
                (group_id, active_dataset),
            )
            reverted_to = None

        # Log undo event
        event_id = str(uuid.uuid4())
        conn.execute(
            """
            INSERT INTO audit_log (
                event_id, dataset_id, timestamp, action, group_id,
                actor, previous_state, new_state, details
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event_id,
                active_dataset,
                now_iso,
                "UNDO_DECISION",
                group_id,
                actor,
                json.dumps(curr_state),
                json.dumps(reverted_to) if reverted_to else None,
                f"Reverted decision for group {group_id} to {reverted_to.get('status') if reverted_to else 'pending'}.",
            ),
        )

    return True


def get_audit_trail(
    group_id: Optional[str] = None,
    dataset_id: Optional[str] = None,
    limit: int = 100,
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Retrieve chronologically ordered audit events."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        if group_id and dataset_id:
            cur = conn.execute(
                "SELECT * FROM audit_log WHERE group_id = ? AND dataset_id = ? ORDER BY id DESC LIMIT ?",
                (group_id, dataset_id, limit),
            )
        elif group_id:
            cur = conn.execute(
                "SELECT * FROM audit_log WHERE group_id = ? ORDER BY id DESC LIMIT ?",
                (group_id, limit),
            )
        elif dataset_id:
            cur = conn.execute(
                "SELECT * FROM audit_log WHERE dataset_id = ? ORDER BY id DESC LIMIT ?",
                (dataset_id, limit),
            )
        else:
            cur = conn.execute(
                "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?",
                (limit,),
            )
        events = []
        for r in cur.fetchall():
            item = dict(r)
            if item.get("previous_state"):
                item["previous_state"] = json.loads(item["previous_state"])
            if item.get("new_state"):
                item["new_state"] = json.loads(item["new_state"])
            events.append(item)
        return events


def save_merged_products(products: List[Dict[str, Any]], db_path: Optional[Path] = None) -> None:
    """Persist generated canonical products into the database."""
    init_db(db_path)
    now_iso = datetime.now(timezone.utc).isoformat()
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM merged_products;")
        for p in products:
            conn.execute(
                """
                INSERT INTO merged_products (
                    canonical_product_id, group_id, canonical_title, brand, category, gtin,
                    qty_value, qty_unit, base_unit, total_qty_base, median_price, min_price,
                    max_price, total_units_sold_30d, member_count, member_listing_ids,
                    field_provenance, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    p["canonical_product_id"],
                    p.get("group_id"),
                    p["canonical_title"],
                    p.get("brand"),
                    p.get("category"),
                    p.get("gtin"),
                    p.get("qty_value"),
                    p.get("qty_unit"),
                    p.get("base_unit"),
                    p.get("total_qty_base"),
                    p.get("median_price"),
                    p.get("min_price"),
                    p.get("max_price"),
                    p.get("total_units_sold_30d", 0),
                    p["member_count"],
                    json.dumps(p["member_listing_ids"]),
                    json.dumps(p.get("field_provenance", {})),
                    p.get("created_at", now_iso),
                ),
            )


def get_merged_products(db_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Retrieve stored canonical products."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cur = conn.execute("SELECT * FROM merged_products ORDER BY total_units_sold_30d DESC")
        prods = []
        for r in cur.fetchall():
            p = dict(r)
            p["member_listing_ids"] = json.loads(p["member_listing_ids"])
            if p.get("field_provenance"):
                p["field_provenance"] = json.loads(p["field_provenance"])
            prods.append(p)
        return prods


def clear_decisions(
    dataset_id: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> None:
    """Clear stored decisions and audit logs, optionally scoped to a dataset."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        if dataset_id:
            conn.execute("DELETE FROM decisions WHERE dataset_id = ?", (dataset_id,))
            conn.execute("DELETE FROM audit_log WHERE dataset_id = ?", (dataset_id,))
        else:
            conn.execute("DELETE FROM decisions;")
            conn.execute("DELETE FROM audit_log;")
            conn.execute("DELETE FROM merged_products;")
