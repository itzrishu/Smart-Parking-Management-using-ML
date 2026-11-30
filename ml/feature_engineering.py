"""
ml/feature_engineering.py
--------------------------
Extracts features from MongoDB parking_sessions for ML training.
"""
import numpy as np


def extract_features(db):
    """
    Build occupancy examples from real completed MongoDB session boundaries.
    Each entry/exit timestamp is labelled by whether any session overlaps it.
    """
    zones = list(db.parking_zones.find(
        {}, {"zone_name": 1, "total_slots": 1}
    ).sort("zone_name", 1))
    zone_indexes = {zone["_id"]: index for index, zone in enumerate(zones)}
    slots_by_zone = {index: zone.get("total_slots", 0) for index, zone in enumerate(zones)}

    sessions = list(db.parking_sessions.find(
        {
            "status": "completed",
            "entry_time": {"$exists": True},
            "exit_time": {"$exists": True, "$ne": None},
        },
        {"entry_time": 1, "exit_time": 1, "zone_id": 1}
    ))

    sessions_by_zone = {}
    for session in sessions:
        zone_index = zone_indexes.get(session.get("zone_id"))
        entry = session.get("entry_time")
        exit_time = session.get("exit_time")
        if zone_index is None or entry is None or exit_time is None or exit_time <= entry:
            continue
        sessions_by_zone.setdefault(zone_index, []).append((entry, exit_time))

    samples = []
    labels = []
    availability_by_zone = {}
    for zone_index, zone_sessions in sessions_by_zone.items():
        event_times = sorted({time for entry, exit_time in zone_sessions for time in (entry, exit_time)})
        zone_slots = slots_by_zone[zone_index]
        for observed_at in event_times:
            occupied = sum(
                1 for entry, exit_time in zone_sessions
                if entry <= observed_at < exit_time
            )
            occupancy_class = int(occupied > 0)
            samples.append([
                observed_at.hour,
                observed_at.weekday(),
                int(observed_at.weekday() >= 5),
                observed_at.month,
                zone_index,
            ])
            labels.append(occupancy_class)
            availability_by_zone.setdefault(str(zone_index), {}).setdefault(
                str(occupancy_class), []
            ).append(max(zone_slots - occupied, 0))

    feature_cols = ["hour_of_day", "day_of_week", "is_weekend", "month", "zone_index"]
    if not samples:
        return None, None, feature_cols, {}

    availability_means = {
        zone_index: {
            occupancy_class: float(np.mean(counts))
            for occupancy_class, counts in classes.items()
        }
        for zone_index, classes in availability_by_zone.items()
    }
    return np.asarray(samples), np.asarray(labels), feature_cols, availability_means


def build_prediction_input(hour, day_of_week, month, zone_index):
    """
    Build a single prediction feature vector from user inputs.
    Returns numpy array with shape (1, n_features).
    """
    is_weekend = int(day_of_week >= 5)
    return np.array([[hour, day_of_week, is_weekend, month, zone_index]])
