"""
routes/dashboard.py – Admin Dashboard
"""
from flask import Blueprint, render_template, jsonify
from config import get_db
from datetime import datetime, timedelta

bp = Blueprint("dashboard", __name__)


@bp.route("/")
def index():
    return render_template("dashboard.html")


@bp.route("/api/dashboard/stats")
def stats():
    db = get_db()

    total     = db.parking_slots.count_documents({})
    occupied  = db.parking_slots.count_documents({"status": "occupied"})
    available = db.parking_slots.count_documents({"status": "available"})
    reserved  = db.parking_slots.count_documents({"status": "reserved"})
    maintenance = db.parking_slots.count_documents({"status": "maintenance"})

    # Active sessions
    active_sessions = db.parking_sessions.count_documents({"status": "active"})

    # Today's revenue
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    rev_pipeline = [
        {"$match": {"status": "completed", "exit_time": {"$gte": today_start}, "fee": {"$ne": None}}},
        {"$group": {"_id": None, "total": {"$sum": "$fee"}}}
    ]
    today_rev_res = list(db.parking_sessions.aggregate(rev_pipeline))
    today_revenue = round(today_rev_res[0]["total"] if today_rev_res else 0, 2)

    # Total revenue
    total_rev_pipeline = [
        {"$match": {"status": "completed", "fee": {"$ne": None}}},
        {"$group": {"_id": None, "total": {"$sum": "$fee"}}}
    ]
    total_rev_res = list(db.parking_sessions.aggregate(total_rev_pipeline))
    total_revenue = round(total_rev_res[0]["total"] if total_rev_res else 0, 2)

    # Counts
    total_vehicles    = db.vehicles.count_documents({})
    total_sessions    = db.parking_sessions.count_documents({})
    total_zones       = db.parking_zones.count_documents({})
    detection_count   = db.detection_logs.count_documents({})
    prediction_count  = db.prediction_history.count_documents({})

    return jsonify({
        "slots": {
            "total": total, "occupied": occupied,
            "available": available, "reserved": reserved,
            "maintenance": maintenance,
            "occupancy_pct": round(occupied / total * 100, 1) if total else 0
        },
        "sessions": {"active": active_sessions, "total": total_sessions},
        "revenue":  {"today": today_revenue, "total": total_revenue},
        "counts":   {
            "vehicles": total_vehicles,
            "zones":    total_zones,
            "detections": detection_count,
            "predictions": prediction_count
        }
    })


@bp.route("/api/dashboard/recent_sessions")
def recent_sessions():
    db  = get_db()
    raw = list(db.parking_sessions.find(
        {},
        {"vehicle_id": 1, "zone_id": 1, "entry_time": 1,
         "exit_time": 1, "fee": 1, "status": 1, "payment_status": 1}
    ).sort("entry_time", -1).limit(10))

    result = []
    for s in raw:
        # Enrich with vehicle license plate
        veh = db.vehicles.find_one({"_id": s.get("vehicle_id")}, {"license_plate": 1, "owner_name": 1})
        zone = db.parking_zones.find_one({"_id": s.get("zone_id")}, {"zone_name": 1})
        result.append({
            "id":           str(s["_id"]),
            "vehicle":      veh["license_plate"] if veh else "N/A",
            "owner":        veh["owner_name"] if veh else "N/A",
            "zone":         zone["zone_name"] if zone else "N/A",
            "entry_time":   s["entry_time"].strftime("%d %b %Y %H:%M") if s.get("entry_time") else "N/A",
            "exit_time":    s["exit_time"].strftime("%d %b %Y %H:%M") if s.get("exit_time") else "Still Parked",
            "fee":          f"₹{s['fee']:.2f}" if s.get("fee") else "—",
            "status":       s.get("status", "unknown"),
            "payment":      s.get("payment_status", "pending"),
        })

    return jsonify(result)
