"""
database/aggregations.py
------------------------
9 meaningful aggregation pipelines using PyMongo.
Each function returns a list of result documents.
"""


# ── 1. Occupancy Rate Per Zone ────────────────────────────────────────────────
def occupancy_rate_per_zone(db):
    """
    For each zone, compute: total slots, occupied count, and occupancy %.
    Uses $lookup to join parking_slots with parking_zones.
    """
    return list(db.parking_slots.aggregate([
        {
            "$group": {
                "_id": "$zone_id",
                "total_slots":    {"$sum": 1},
                "occupied_slots": {"$sum": {"$cond": [{"$eq": ["$status", "occupied"]}, 1, 0]}},
                "available_slots":{"$sum": {"$cond": [{"$eq": ["$status", "available"]}, 1, 0]}},
                "reserved_slots": {"$sum": {"$cond": [{"$eq": ["$status", "reserved"]}, 1, 0]}},
            }
        },
        {
            "$lookup": {
                "from": "parking_zones",
                "localField": "_id",
                "foreignField": "_id",
                "as": "zone"
            }
        },
        {"$unwind": "$zone"},
        {
            "$project": {
                "zone_name":       "$zone.zone_name",
                "floor":           "$zone.floor",
                "zone_type":       "$zone.zone_type",
                "total_slots":     1,
                "occupied_slots":  1,
                "available_slots": 1,
                "reserved_slots":  1,
                "occupancy_pct": {
                    "$round": [
                        {"$multiply": [
                            {"$divide": ["$occupied_slots", "$total_slots"]},
                            100
                        ]},
                        1
                    ]
                }
            }
        },
        {"$sort": {"occupancy_pct": -1}}
    ]))


# ── 2. Daily Revenue (Last 30 Days) ──────────────────────────────────────────
def daily_revenue_last_30_days(db):
    """
    Sum of parking fees grouped by calendar date for the last 30 days.
    Uses $dateToString to group by YYYY-MM-DD.
    """
    from datetime import datetime, timedelta
    cutoff = datetime.now() - timedelta(days=30)

    return list(db.parking_sessions.aggregate([
        {
            "$match": {
                "status": "completed",
                "exit_time": {"$gte": cutoff},
                "fee": {"$ne": None}
            }
        },
        {
            "$group": {
                "_id": {
                    "$dateToString": {"format": "%Y-%m-%d", "date": "$exit_time"}
                },
                "total_revenue": {"$sum": "$fee"},
                "session_count": {"$sum": 1},
                "avg_fee":        {"$avg": "$fee"}
            }
        },
        {"$sort": {"_id": 1}},
        {
            "$project": {
                "date":          "$_id",
                "total_revenue": {"$round": ["$total_revenue", 2]},
                "session_count": 1,
                "avg_fee":       {"$round": ["$avg_fee", 2]},
                "_id": 0
            }
        }
    ]))


# ── 3. Peak Hours Analysis ────────────────────────────────────────────────────
def peak_hours_analysis(db):
    """
    Sessions count grouped by hour of day to identify parking peak times.
    Uses $hour operator to extract hour from entry_time.
    """
    return list(db.parking_sessions.aggregate([
        {
            "$group": {
                "_id": {"$hour": "$entry_time"},
                "session_count":  {"$sum": 1},
                "total_revenue":  {"$sum": {"$ifNull": ["$fee", 0]}},
                "avg_duration":   {"$avg": {"$ifNull": ["$duration_hours", 0]}}
            }
        },
        {"$sort": {"_id": 1}},
        {
            "$project": {
                "hour":           "$_id",
                "session_count":  1,
                "total_revenue":  {"$round": ["$total_revenue", 2]},
                "avg_duration":   {"$round": ["$avg_duration", 2]},
                "_id": 0
            }
        }
    ]))


# ── 4. Vehicle Type Distribution ──────────────────────────────────────────────
def vehicle_type_distribution(db):
    """
    Count and percentage of each vehicle type registered in the system.
    Uses $facet to compute totals in a single pass.
    """
    total = db.vehicles.count_documents({})
    return list(db.vehicles.aggregate([
        {
            "$group": {
                "_id":   "$vehicle_type",
                "count": {"$sum": 1}
            }
        },
        {
            "$project": {
                "vehicle_type": "$_id",
                "count": 1,
                "percentage": {
                    "$round": [
                        {"$multiply": [{"$divide": ["$count", total]}, 100]},
                        1
                    ]
                },
                "_id": 0
            }
        },
        {"$sort": {"count": -1}}
    ]))


# ── 5. Average Session Duration Per Zone ──────────────────────────────────────
def avg_session_duration_per_zone(db):
    """
    Average parking duration (hours) and revenue per zone.
    Joins sessions with zones via $lookup.
    """
    return list(db.parking_sessions.aggregate([
        {
            "$match": {
                "status": "completed",
                "duration_hours": {"$ne": None}
            }
        },
        {
            "$group": {
                "_id":          "$zone_id",
                "avg_duration": {"$avg": "$duration_hours"},
                "total_revenue":{"$sum": "$fee"},
                "session_count":{"$sum": 1},
                "max_duration": {"$max": "$duration_hours"},
                "min_duration": {"$min": "$duration_hours"}
            }
        },
        {
            "$lookup": {
                "from": "parking_zones",
                "localField": "_id",
                "foreignField": "_id",
                "as": "zone"
            }
        },
        {"$unwind": "$zone"},
        {
            "$project": {
                "zone_name":     "$zone.zone_name",
                "zone_type":     "$zone.zone_type",
                "avg_duration":  {"$round": ["$avg_duration", 2]},
                "total_revenue": {"$round": ["$total_revenue", 2]},
                "session_count": 1,
                "max_duration":  {"$round": ["$max_duration", 2]},
                "min_duration":  {"$round": ["$min_duration", 2]},
                "_id": 0
            }
        },
        {"$sort": {"avg_duration": -1}}
    ]))


# ── 6. Top 10 Most Frequent Vehicles ─────────────────────────────────────────
def top_frequent_vehicles(db):
    """
    Vehicles that have used the parking the most, with total spend.
    Three-way join: sessions → vehicles.
    """
    return list(db.parking_sessions.aggregate([
        {
            "$group": {
                "_id":          "$vehicle_id",
                "visit_count":  {"$sum": 1},
                "total_spent":  {"$sum": {"$ifNull": ["$fee", 0]}},
                "avg_duration": {"$avg": {"$ifNull": ["$duration_hours", 0]}}
            }
        },
        {"$sort": {"visit_count": -1}},
        {"$limit": 10},
        {
            "$lookup": {
                "from": "vehicles",
                "localField": "_id",
                "foreignField": "_id",
                "as": "vehicle"
            }
        },
        {"$unwind": "$vehicle"},
        {
            "$project": {
                "license_plate":  "$vehicle.license_plate",
                "owner_name":     "$vehicle.owner_name",
                "vehicle_type":   "$vehicle.vehicle_type",
                "visit_count":    1,
                "total_spent":    {"$round": ["$total_spent", 2]},
                "avg_duration":   {"$round": ["$avg_duration", 2]},
                "_id": 0
            }
        }
    ]))


# ── 7. Idle Slots (Never Used) ────────────────────────────────────────────────
def idle_slots(db):
    """
    Find parking slots that have never had a completed session.
    Uses $lookup with pipeline to find slots with no sessions.
    """
    return list(db.parking_slots.aggregate([
        {
            "$lookup": {
                "from": "parking_sessions",
                "let":  {"slot_id": "$_id"},
                "pipeline": [
                    {"$match": {"$expr": {"$eq": ["$slot_id", "$$slot_id"]}}},
                    {"$count": "cnt"}
                ],
                "as": "sessions"
            }
        },
        {
            "$match": {"sessions": []}
        },
        {
            "$lookup": {
                "from": "parking_zones",
                "localField": "zone_id",
                "foreignField": "_id",
                "as": "zone"
            }
        },
        {"$unwind": "$zone"},
        {
            "$project": {
                "slot_number": 1,
                "status":      1,
                "floor":       1,
                "zone_name":   "$zone.zone_name",
                "_id": 0
            }
        },
        {"$limit": 20}
    ]))


# ── 8. Monthly Revenue Comparison ─────────────────────────────────────────────
def monthly_revenue_comparison(db):
    """
    Revenue grouped by month and year for the past 6 months.
    Uses $dateToString with %Y-%m format.
    """
    from datetime import datetime, timedelta
    cutoff = datetime.now() - timedelta(days=180)

    return list(db.parking_sessions.aggregate([
        {
            "$match": {
                "status": "completed",
                "exit_time": {"$gte": cutoff},
                "fee": {"$ne": None}
            }
        },
        {
            "$group": {
                "_id": {
                    "$dateToString": {"format": "%Y-%m", "date": "$exit_time"}
                },
                "total_revenue":  {"$sum": "$fee"},
                "session_count":  {"$sum": 1},
                "unique_vehicles":{"$addToSet": "$vehicle_id"},
                "avg_fee":        {"$avg": "$fee"}
            }
        },
        {"$sort": {"_id": 1}},
        {
            "$project": {
                "month":           "$_id",
                "total_revenue":   {"$round": ["$total_revenue", 2]},
                "session_count":   1,
                "unique_vehicles": {"$size": "$unique_vehicles"},
                "avg_fee":         {"$round": ["$avg_fee", 2]},
                "_id": 0
            }
        }
    ]))


# ── 9. Zone Efficiency Score ──────────────────────────────────────────────────
def zone_efficiency_score(db):
    """
    Composite score per zone combining: revenue, occupancy rate, and sessions.
    Uses $lookup + $group with custom scoring formula.
    """
    return list(db.parking_zones.aggregate([
        {
            "$lookup": {
                "from": "parking_slots",
                "localField": "_id",
                "foreignField": "zone_id",
                "as": "slots"
            }
        },
        {
            "$lookup": {
                "from": "parking_sessions",
                "localField": "_id",
                "foreignField": "zone_id",
                "as": "sessions"
            }
        },
        {
            "$project": {
                "zone_name":    1,
                "zone_type":    1,
                "rate_per_hour":1,
                "total_slots":  1,
                "total_sessions":{"$size": "$sessions"},
                "completed_sessions": {
                    "$size": {
                        "$filter": {
                            "input": "$sessions",
                            "as":    "s",
                            "cond":  {"$eq": ["$$s.status", "completed"]}
                        }
                    }
                },
                "total_revenue": {"$sum": "$sessions.fee"},
                "occupied_now": {
                    "$size": {
                        "$filter": {
                            "input": "$slots",
                            "as":    "sl",
                            "cond":  {"$eq": ["$$sl.status", "occupied"]}
                        }
                    }
                }
            }
        },
        {
            "$addFields": {
                "occupancy_rate": {
                    "$cond": [
                        {"$gt": ["$total_slots", 0]},
                        {"$multiply": [
                            {"$divide": ["$occupied_now", "$total_slots"]},
                            100
                        ]},
                        0
                    ]
                },
                "efficiency_score": {
                    "$add": [
                        {"$multiply": [
                            {"$cond": [
                                {"$gt": ["$total_slots", 0]},
                                {"$divide": ["$occupied_now", "$total_slots"]},
                                0
                            ]},
                            50
                        ]},
                        {"$multiply": [
                            {"$cond": [
                                {"$gt": ["$total_revenue", 0]},
                                {"$divide": [{"$min": ["$total_revenue", 10000]}, 10000]},
                                0
                            ]},
                            50
                        ]}
                    ]
                }
            }
        },
        {
            "$project": {
                "zone_name":          1,
                "zone_type":          1,
                "rate_per_hour":      1,
                "total_slots":        1,
                "total_sessions":     1,
                "completed_sessions": 1,
                "total_revenue":      {"$round": ["$total_revenue", 2]},
                "occupancy_rate":     {"$round": ["$occupancy_rate", 1]},
                "efficiency_score":   {"$round": ["$efficiency_score", 1]},
                "_id": 1
            }
        },
        {"$sort": {"efficiency_score": -1}}
    ]))


# ── Registry ──────────────────────────────────────────────────────────────────
PIPELINE_REGISTRY = {
    "occupancy_rate_per_zone":      occupancy_rate_per_zone,
    "daily_revenue_last_30_days":   daily_revenue_last_30_days,
    "peak_hours_analysis":          peak_hours_analysis,
    "vehicle_type_distribution":    vehicle_type_distribution,
    "avg_session_duration_per_zone":avg_session_duration_per_zone,
    "top_frequent_vehicles":        top_frequent_vehicles,
    "idle_slots":                   idle_slots,
    "monthly_revenue_comparison":   monthly_revenue_comparison,
    "zone_efficiency_score":        zone_efficiency_score,
}

PIPELINE_DESCRIPTIONS = {
    "occupancy_rate_per_zone":       "Calculates occupancy % for each zone using $group + $lookup",
    "daily_revenue_last_30_days":    "Sums parking fees by day for last 30 days using $dateToString",
    "peak_hours_analysis":           "Groups sessions by hour to find peak parking times using $hour",
    "vehicle_type_distribution":     "Counts vehicles by type with percentage using $group",
    "avg_session_duration_per_zone": "Average parking duration & revenue per zone using $avg + $lookup",
    "top_frequent_vehicles":         "Top 10 most frequent visitors with total spend using $sort + $lookup",
    "idle_slots":                    "Finds slots with zero sessions using $lookup pipeline + empty match",
    "monthly_revenue_comparison":    "Month-by-month revenue over 6 months using $dateToString %Y-%m",
    "zone_efficiency_score":         "Composite zone efficiency score using $addFields with formula",
}


def run_pipeline(db, name):
    """Run a named pipeline and return results."""
    fn = PIPELINE_REGISTRY.get(name)
    if not fn:
        raise ValueError(f"Unknown pipeline: {name}")
    return fn(db)
