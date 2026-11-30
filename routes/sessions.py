"""
routes/sessions.py – Parking Sessions (Entry/Exit) CRUD
"""
from flask import Blueprint, request, jsonify, render_template
from bson import ObjectId
from datetime import datetime
from config import get_db

bp = Blueprint("sessions", __name__)


def _serialize(s, vehicle_plate=None, slot_num=None, zone_name=None):
    return {
        "id":             str(s["_id"]),
        "vehicle_id":     str(s.get("vehicle_id", "")),
        "vehicle_plate":  vehicle_plate or "N/A",
        "slot_id":        str(s.get("slot_id", "")),
        "slot_number":    slot_num or "N/A",
        "zone_id":        str(s.get("zone_id", "")),
        "zone_name":      zone_name or "N/A",
        "entry_time":     s["entry_time"].strftime("%d %b %Y %H:%M") if s.get("entry_time") else "",
        "exit_time":      s["exit_time"].strftime("%d %b %Y %H:%M") if s.get("exit_time") else "",
        "duration_hours": round(s.get("duration_hours") or 0, 2),
        "fee":            round(s.get("fee") or 0, 2),
        "payment_status": s.get("payment_status", "pending"),
        "status":         s.get("status", "active"),
        "created_at":     s["created_at"].strftime("%d %b %Y") if s.get("created_at") else ""
    }


@bp.route("/sessions")
def sessions_page():
    return render_template("sessions.html")


@bp.route("/api/sessions", methods=["GET"])
def list_sessions():
    db     = get_db()
    status = request.args.get("status", "")
    query  = {}
    if status:
        query["status"] = status

    raw = list(db.parking_sessions.find(query).sort("entry_time", -1).limit(100))

    # Bulk enrich
    veh_ids  = [s.get("vehicle_id")  for s in raw if s.get("vehicle_id")]
    slot_ids = [s.get("slot_id")     for s in raw if s.get("slot_id")]
    zone_ids = [s.get("zone_id")     for s in raw if s.get("zone_id")]

    vehs  = {str(v["_id"]): v["license_plate"]
             for v in db.vehicles.find({"_id": {"$in": veh_ids}}, {"license_plate": 1})}
    slots = {str(sl["_id"]): sl["slot_number"]
             for sl in db.parking_slots.find({"_id": {"$in": slot_ids}}, {"slot_number": 1})}
    zones = {str(z["_id"]): z["zone_name"]
             for z in db.parking_zones.find({"_id": {"$in": zone_ids}}, {"zone_name": 1})}

    return jsonify([
        _serialize(s,
                   vehs.get(str(s.get("vehicle_id"))),
                   slots.get(str(s.get("slot_id"))),
                   zones.get(str(s.get("zone_id"))))
        for s in raw
    ])


# ── Vehicle Entry ─────────────────────────────────────────────────────────────
@bp.route("/api/sessions/entry", methods=["POST"])
def vehicle_entry():
    db   = get_db()
    data = request.get_json()

    # Validate vehicle
    vehicle = db.vehicles.find_one({"_id": ObjectId(data["vehicle_id"])})
    if not vehicle:
        return jsonify({"error": "Vehicle not found"}), 404

    # Check already parked
    already = db.parking_sessions.find_one(
        {"vehicle_id": ObjectId(data["vehicle_id"]), "status": "active"})
    if already:
        return jsonify({"error": "Vehicle already has an active session"}), 409

    # Find available slot (prefer requested zone)
    zone_id = data.get("zone_id")
    slot_query = {"status": "available"}
    if zone_id:
        slot_query["zone_id"] = ObjectId(zone_id)

    slot = db.parking_slots.find_one(slot_query)
    if not slot:
        return jsonify({"error": "No available slots" + (f" in selected zone" if zone_id else "")}), 404

    zone = db.parking_zones.find_one({"_id": slot["zone_id"]})
    entry_time = datetime.now()

    # Create session
    session = {
        "vehicle_id":    vehicle["_id"],
        "slot_id":       slot["_id"],
        "zone_id":       slot["zone_id"],
        "entry_time":    entry_time,
        "exit_time":     None,
        "duration_hours":None,
        "fee":           None,
        "payment_status":"pending",
        "status":        "active",
        "created_at":    entry_time
    }
    res = db.parking_sessions.insert_one(session)

    # Mark slot as occupied
    db.parking_slots.update_one({"_id": slot["_id"]}, {"$set": {"status": "occupied"}})

    return jsonify({
        "message":    "Entry recorded",
        "session_id": str(res.inserted_id),
        "slot":       slot["slot_number"],
        "zone":       zone["zone_name"] if zone else "N/A",
        "entry_time": entry_time.strftime("%d %b %Y %H:%M")
    }), 201


# ── Vehicle Exit ──────────────────────────────────────────────────────────────
@bp.route("/api/sessions/exit/<session_id>", methods=["POST"])
def vehicle_exit(session_id):
    db      = get_db()
    session = db.parking_sessions.find_one(
        {"_id": ObjectId(session_id), "status": "active"})
    if not session:
        return jsonify({"error": "Active session not found"}), 404

    exit_time      = datetime.now()
    duration_hours = (exit_time - session["entry_time"]).total_seconds() / 3600
    duration_hours = max(round(duration_hours, 2), 0.25)   # minimum 15 min

    # Fetch rate
    zone = db.parking_zones.find_one({"_id": session["zone_id"]})
    rate = zone["rate_per_hour"] if zone else 30.0
    fee  = round(duration_hours * rate, 2)

    # Update session
    db.parking_sessions.update_one(
        {"_id": session["_id"]},
        {"$set": {
            "exit_time":      exit_time,
            "duration_hours": duration_hours,
            "fee":            fee,
            "payment_status": "paid",
            "status":         "completed"
        }}
    )

    # Free the slot
    db.parking_slots.update_one(
        {"_id": session["slot_id"]},
        {"$set": {"status": "available"}}
    )

    return jsonify({
        "message":        "Exit recorded",
        "exit_time":      exit_time.strftime("%d %b %Y %H:%M"),
        "duration_hours": duration_hours,
        "fee":            fee,
        "rate_per_hour":  rate
    })


@bp.route("/api/sessions/<sid>", methods=["DELETE"])
def delete_session(sid):
    db      = get_db()
    session = db.parking_sessions.find_one({"_id": ObjectId(sid)})
    if not session:
        return jsonify({"error": "Session not found"}), 404
    if session.get("status") == "active":
        # Free the slot too
        db.parking_slots.update_one(
            {"_id": session["slot_id"]},
            {"$set": {"status": "available"}}
        )
    db.parking_sessions.delete_one({"_id": ObjectId(sid)})
    return jsonify({"message": "Session deleted"})


@bp.route("/api/sessions/active-by-plate", methods=["GET"])
def active_by_plate():
    """Find active session by license plate."""
    db    = get_db()
    plate = request.args.get("plate", "").upper().strip()
    if not plate:
        return jsonify({"error": "plate param required"}), 400
    vehicle = db.vehicles.find_one({"license_plate": plate})
    if not vehicle:
        return jsonify({"error": "Vehicle not found"}), 404
    session = db.parking_sessions.find_one(
        {"vehicle_id": vehicle["_id"], "status": "active"})
    if not session:
        return jsonify({"error": "No active session for this vehicle"}), 404

    slot = db.parking_slots.find_one({"_id": session["slot_id"]})
    zone = db.parking_zones.find_one({"_id": session["zone_id"]})
    duration = (datetime.now() - session["entry_time"]).total_seconds() / 3600
    rate = zone["rate_per_hour"] if zone else 30.0

    return jsonify({
        "session_id":    str(session["_id"]),
        "vehicle_plate": plate,
        "slot":          slot["slot_number"] if slot else "N/A",
        "zone":          zone["zone_name"]   if zone else "N/A",
        "entry_time":    session["entry_time"].strftime("%d %b %Y %H:%M"),
        "duration_hrs":  round(duration, 2),
        "estimated_fee": round(duration * rate, 2)
    })
