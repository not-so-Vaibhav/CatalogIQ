"""Unit tests for SQLite decision store, audit logging, and undo engine."""

from pathlib import Path

import pytest

from catalogiq.store import (
    clear_decisions,
    get_all_decisions,
    get_audit_trail,
    get_connection,
    get_decision,
    get_merged_products,
    init_db,
    record_decision,
    save_merged_products,
    undo_decision,
)


@pytest.fixture
def temp_db(tmp_path: Path) -> Path:
    """Fixture providing a temporary SQLite database path."""
    db_file = tmp_path / "test_catalogiq.db"
    init_db(db_file)
    return db_file


def test_init_db_and_wal_mode(temp_db: Path):
    """Test schema initialization and WAL mode activation."""
    with get_connection(temp_db) as conn:
        cur = conn.execute("PRAGMA journal_mode;")
        mode = cur.fetchone()[0]
        assert mode.lower() == "wal"

        # Check tables exist
        tables = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table';"
            ).fetchall()
        ]
        assert "decisions" in tables
        assert "audit_log" in tables
        assert "merged_products" in tables


def test_record_decision_and_retrieve(temp_db: Path):
    """Test saving decisions and retrieving them."""
    # Record approval
    dec = record_decision(
        group_id="GRP-001",
        status="approved",
        decision_type="approve",
        member_ids=["LID-101", "LID-102"],
        canonical_id="LID-101",
        notes="Verified identical products",
        actor="lead_analyst",
        db_path=temp_db,
    )
    assert dec["status"] == "approved"
    assert dec["group_id"] == "GRP-001"

    fetched = get_decision("GRP-001", db_path=temp_db)
    assert fetched is not None
    assert fetched["status"] == "approved"
    assert fetched["decision_type"] == "approve"
    assert fetched["canonical_id"] == "LID-101"
    assert fetched["member_ids"] == ["LID-101", "LID-102"]
    assert fetched["notes"] == "Verified identical products"

    all_decs = get_all_decisions(db_path=temp_db)
    assert len(all_decs) == 1
    assert all_decs[0]["group_id"] == "GRP-001"


def test_record_rejection_and_split(temp_db: Path):
    """Test rejection and split actions."""
    record_decision(
        group_id="GRP-REJ",
        status="rejected",
        decision_type="reject",
        member_ids=["LID-201", "LID-202"],
        db_path=temp_db,
    )
    rej = get_decision("GRP-REJ", db_path=temp_db)
    assert rej["status"] == "rejected"
    assert rej["decision_type"] == "reject"

    record_decision(
        group_id="GRP-SPLIT",
        status="partial",
        decision_type="split",
        member_ids=["LID-301"],
        db_path=temp_db,
    )
    split_dec = get_decision("GRP-SPLIT", db_path=temp_db)
    assert split_dec["status"] == "partial"
    assert split_dec["decision_type"] == "split"


def test_undo_decision_to_previous_state(temp_db: Path):
    """Test reversible undo returning to previous decision state."""
    # 1. Initial decision: reject
    record_decision(
        group_id="GRP-002",
        status="rejected",
        decision_type="reject",
        member_ids=["LID-401", "LID-402"],
        notes="Initial rejection",
        db_path=temp_db,
    )

    # 2. Modify decision to approve
    record_decision(
        group_id="GRP-002",
        status="approved",
        decision_type="approve",
        member_ids=["LID-401", "LID-402"],
        canonical_id="LID-401",
        notes="Changed mind after checking image",
        db_path=temp_db,
    )

    curr = get_decision("GRP-002", db_path=temp_db)
    assert curr["status"] == "approved"

    # 3. Undo decision -> should revert back to rejected
    undone = undo_decision("GRP-002", db_path=temp_db)
    assert undone is True

    reverted = get_decision("GRP-002", db_path=temp_db)
    assert reverted is not None
    assert reverted["status"] == "rejected"
    assert reverted["decision_type"] == "reject"
    assert reverted["notes"] == "Initial rejection"


def test_undo_decision_to_pending(temp_db: Path):
    """Test undoing a first-time decision deletes the record, restoring pending status."""
    record_decision(
        group_id="GRP-003",
        status="approved",
        decision_type="approve",
        member_ids=["LID-501", "LID-502"],
        db_path=temp_db,
    )
    assert get_decision("GRP-003", db_path=temp_db) is not None

    undone = undo_decision("GRP-003", db_path=temp_db)
    assert undone is True
    # Record is deleted -> pending
    assert get_decision("GRP-003", db_path=temp_db) is None

    # Undoing again returns False (nothing to undo)
    assert undo_decision("GRP-003", db_path=temp_db) is False


def test_audit_trail(temp_db: Path):
    """Test audit log events recording and filtering."""
    record_decision(
        group_id="GRP-AUDIT",
        status="approved",
        decision_type="approve",
        member_ids=["LID-601", "LID-602"],
        actor="analyst_alice",
        db_path=temp_db,
    )

    trail = get_audit_trail(group_id="GRP-AUDIT", db_path=temp_db)
    assert len(trail) == 1
    event = trail[0]
    assert event["group_id"] == "GRP-AUDIT"
    assert event["action"] == "APPROVE_GROUP"
    assert event["actor"] == "analyst_alice"
    assert event["previous_state"] is None
    assert event["new_state"]["status"] == "approved"

    # Now undo and check audit trail has undo event
    undo_decision("GRP-AUDIT", actor="supervisor_bob", db_path=temp_db)
    trail_updated = get_audit_trail(group_id="GRP-AUDIT", db_path=temp_db)
    assert len(trail_updated) == 2
    assert trail_updated[0]["action"] == "UNDO_DECISION"
    assert trail_updated[0]["actor"] == "supervisor_bob"

    # Global audit trail without group filter
    all_trail = get_audit_trail(db_path=temp_db)
    assert len(all_trail) == 2


def test_save_and_get_merged_products(temp_db: Path):
    """Test persistence and retrieval of canonical merged products."""
    products = [
        {
            "canonical_product_id": "CAN-001",
            "group_id": "GRP-001",
            "canonical_title": "Tata Salt 1 kg",
            "brand": "Tata",
            "category": "Food & Beverage > Staples",
            "gtin": "8901030000000",
            "qty_value": 1.0,
            "qty_unit": "kg",
            "base_unit": "g",
            "total_qty_base": 1000.0,
            "median_price": 28.0,
            "min_price": 26.0,
            "max_price": 30.0,
            "total_units_sold_30d": 120,
            "member_count": 3,
            "member_listing_ids": ["L-1", "L-2", "L-3"],
            "field_provenance": {"canonical_title": {"rule": "shortest_frequent_title"}},
        },
        {
            "canonical_product_id": "CAN-002",
            "group_id": "GRP-002",
            "canonical_title": "Fortune Sunflower Oil 1 L",
            "brand": "Fortune",
            "category": "Food & Beverage > Oils",
            "gtin": "8901030000001",
            "qty_value": 1.0,
            "qty_unit": "l",
            "base_unit": "ml",
            "total_qty_base": 1000.0,
            "median_price": 140.0,
            "min_price": 135.0,
            "max_price": 145.0,
            "total_units_sold_30d": 350,
            "member_count": 2,
            "member_listing_ids": ["L-4", "L-5"],
            "field_provenance": {},
        },
    ]

    save_merged_products(products, db_path=temp_db)
    fetched = get_merged_products(db_path=temp_db)

    # Sorted by total_units_sold_30d descending
    assert len(fetched) == 2
    assert fetched[0]["canonical_product_id"] == "CAN-002"
    assert fetched[0]["total_units_sold_30d"] == 350
    assert fetched[1]["canonical_product_id"] == "CAN-001"
    assert fetched[1]["member_listing_ids"] == ["L-1", "L-2", "L-3"]
    assert fetched[1]["field_provenance"]["canonical_title"]["rule"] == "shortest_frequent_title"


def test_clear_decisions(temp_db: Path):
    """Test clearing all decisions, logs, and merged products."""
    record_decision(
        group_id="GRP-CLR",
        status="approved",
        decision_type="approve",
        member_ids=["L-1"],
        db_path=temp_db,
    )
    assert len(get_all_decisions(db_path=temp_db)) == 1

    clear_decisions(db_path=temp_db)
    assert len(get_all_decisions(db_path=temp_db)) == 0
    assert len(get_audit_trail(db_path=temp_db)) == 0
    assert len(get_merged_products(db_path=temp_db)) == 0


def test_dataset_scoped_decisions(temp_db: Path):
    """Test decisions scoped to dataset_id ensure fresh datasets start with 0 reviewed."""
    record_decision(
        group_id="GRP-RUN1",
        status="approved",
        decision_type="approve",
        member_ids=["L-1", "L-2"],
        dataset_id="run_1",
        db_path=temp_db,
    )
    # Querying run_1 should see 1 decision
    assert len(get_all_decisions(dataset_id="run_1", db_path=temp_db)) == 1

    # Querying a new untouched run_2 should see 0 decisions
    assert len(get_all_decisions(dataset_id="run_2", db_path=temp_db)) == 0


