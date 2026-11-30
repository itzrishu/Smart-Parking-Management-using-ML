"""
database/indexes.py
-------------------
Creates all required indexes for optimal query performance.
"""
from pymongo import ASCENDING, DESCENDING, TEXT


def create_all_indexes(db):
    """Create indexes on all collections."""

    # ── vehicles ──────────────────────────────────────────────────────────────
    db.vehicles.create_index(
        [("license_plate", ASCENDING)],
        unique=True,
        name="idx_license_plate_unique"
    )
    db.vehicles.create_index(
        [("owner_name", TEXT)],
        name="idx_owner_name_text"
    )
    db.vehicles.create_index(
        [("vehicle_type", ASCENDING)],
        name="idx_vehicle_type"
    )

    # ── parking_zones ─────────────────────────────────────────────────────────
    db.parking_zones.create_index(
        [("zone_name", ASCENDING)],
        unique=True,
        name="idx_zone_name_unique"
    )
    db.parking_zones.create_index(
        [("floor", ASCENDING)],
        name="idx_zone_floor"
    )

    # ── parking_slots ─────────────────────────────────────────────────────────
    db.parking_slots.create_index(
        [("slot_number", ASCENDING)],
        unique=True,
        name="idx_slot_number_unique"
    )
    db.parking_slots.create_index(
        [("zone_id", ASCENDING), ("status", ASCENDING)],
        name="idx_slot_zone_status"
    )
    db.parking_slots.create_index(
        [("status", ASCENDING)],
        name="idx_slot_status"
    )
    db.parking_slots.create_index(
        [("floor", ASCENDING)],
        name="idx_slot_floor"
    )

    # ── parking_sessions ──────────────────────────────────────────────────────
    db.parking_sessions.create_index(
        [("vehicle_id", ASCENDING), ("status", ASCENDING)],
        name="idx_session_vehicle_status"
    )
    db.parking_sessions.create_index(
        [("slot_id", ASCENDING), ("status", ASCENDING)],
        name="idx_session_slot_status"
    )
    db.parking_sessions.create_index(
        [("entry_time", DESCENDING)],
        name="idx_session_entry_time"
    )
    db.parking_sessions.create_index(
        [("zone_id", ASCENDING), ("entry_time", DESCENDING)],
        name="idx_session_zone_entry"
    )
    db.parking_sessions.create_index(
        [("status", ASCENDING)],
        name="idx_session_status"
    )

    # ── detection_logs ────────────────────────────────────────────────────────
    db.detection_logs.create_index(
        [("timestamp", DESCENDING)],
        name="idx_detection_timestamp"
    )
    # TTL index – auto-delete logs older than 30 days
    db.detection_logs.create_index(
        [("timestamp", ASCENDING)],
        expireAfterSeconds=2592000,  # 30 * 24 * 60 * 60
        name="idx_detection_ttl"
    )

    # ── prediction_history ────────────────────────────────────────────────────
    db.prediction_history.create_index(
        [("predicted_at", DESCENDING)],
        name="idx_prediction_time"
    )
    db.prediction_history.create_index(
        [("zone_id", ASCENDING), ("predicted_at", DESCENDING)],
        name="idx_prediction_zone_time"
    )

    print("  [OK] All indexes created.")
