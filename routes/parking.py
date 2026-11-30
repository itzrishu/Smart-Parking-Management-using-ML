"""
routes/parking.py – Parking Slots CRUD
"""
from flask import Blueprint, request, jsonify, render_template
from bson import ObjectId
from datetime import datetime
from config import get_db

bp = Blueprint("parking", __name__)


def _serialize(s, zone_name=None):
    return {
        "id":          str(s["_id"]),
        "slot_number": s.get("slot_number"),
        "zone_id":     str(s.get("zone_id", "")),
        "zone_name":   zone_name or "",
        "status":      s.get("status"),
        "floor":       s.get("floor"),
        "vehicle_type":s.get("vehicle_type") or "Any",
        "created_at":  s["created_at"].strftime("%d %b %Y") if s.get("created_at") else ""
    }


@bp.route("/parking-slots")
def slots_page():
    return render_template("parking_slots.html")


@bp.route("/api/parking-slots", methods=["GET"])
def list_slots():
    db      = get_db()
    status  = request.args.get("status", "")
    zone_id = request.args.get("zone_id", "")
    query   = {}
    if status:
        query["status"] = status
    if zone_id:
        try:
            query["zone_id"] = ObjectId(zone_id)
        except Exception:
            pass

    slots = list(db.parking_slots.find(query).sort("slot_number", 1).limit(200))

    # Bulk-fetch zone names
    zone_ids = list({s["zone_id"] for s in slots if s.get("zone_id")})
    zones_map = {str(z["_id"]): z["zone_name"]
                 for z in db.parking_zones.find({"_id": {"$in": zone_ids}}, {"zone_name": 1})}

    return jsonify([_serialize(s, zones_map.get(str(s.get("zone_id")))) for s in slots])


@bp.route("/api/parking-slots/<sid>", methods=["GET"])
def get_slot(sid):
    db = get_db()
    s  = db.parking_slots.find_one({"_id": ObjectId(sid)})
    if not s:
        return jsonify({"error": "Slot not found"}), 404
    zone = db.parking_zones.find_one({"_id": s.get("zone_id")}, {"zone_name": 1})
    return jsonify(_serialize(s, zone["zone_name"] if zone else ""))


@bp.route("/api/parking-slots", methods=["POST"])
def create_slot():
    db   = get_db()
    data = request.get_json()

    # Validate zone exists
    zone = db.parking_zones.find_one({"_id": ObjectId(data["zone_id"])})
    if not zone:
        return jsonify({"error": "Zone not found"}), 404

    # Duplicate slot_number check
    if db.parking_slots.find_one({"slot_number": data["slot_number"]}):
        return jsonify({"error": "Slot number already exists"}), 409

    slot = {
        "slot_number":  data["slot_number"],
        "zone_id":      ObjectId(data["zone_id"]),
        "status":       data.get("status", "available"),
        "floor":        data.get("floor", zone["floor"]),
        "vehicle_type": data.get("vehicle_type"),
        "created_at":   datetime.now()
    }
    res = db.parking_slots.insert_one(slot)
    return jsonify({"message": "Slot created", "id": str(res.inserted_id)}), 201


@bp.route("/api/parking-slots/<sid>", methods=["PUT"])
def update_slot(sid):
    db   = get_db()
    data = request.get_json()
    update = {}
    for field in ["status", "floor", "vehicle_type"]:
        if field in data:
            update[field] = data[field]
    if "zone_id" in data:
        update["zone_id"] = ObjectId(data["zone_id"])
    if not update:
        return jsonify({"error": "No fields to update"}), 400
    db.parking_slots.update_one({"_id": ObjectId(sid)}, {"$set": update})
    return jsonify({"message": "Slot updated"})


@bp.route("/api/parking-slots/<sid>", methods=["DELETE"])
def delete_slot(sid):
    db = get_db()
    active = db.parking_sessions.count_documents(
        {"slot_id": ObjectId(sid), "status": "active"})
    if active > 0:
        return jsonify({"error": "Slot has an active session"}), 400
    db.parking_slots.delete_one({"_id": ObjectId(sid)})
    return jsonify({"message": "Slot deleted"})


@bp.route("/api/parking-slots/available")
def available_slots():
    """Return available slots (optionally filter by zone)."""
    db      = get_db()
    zone_id = request.args.get("zone_id", "")
    query   = {"status": "available"}
    if zone_id:
        try:
            query["zone_id"] = ObjectId(zone_id)
        except Exception:
            pass
    slots = list(db.parking_slots.find(query, {"slot_number": 1, "zone_id": 1, "floor": 1}).limit(50))
    return jsonify([{
        "id":          str(s["_id"]),
        "slot_number": s["slot_number"],
        "floor":       s.get("floor")
    } for s in slots])
