"""
routes/vehicles.py – Vehicles CRUD
"""
from flask import Blueprint, request, jsonify, render_template
from bson import ObjectId
from datetime import datetime
from config import get_db

bp = Blueprint("vehicles", __name__)


def _serialize(v):
    return {
        "id":           str(v["_id"]),
        "license_plate":v.get("license_plate"),
        "vehicle_type": v.get("vehicle_type"),
        "owner_name":   v.get("owner_name"),
        "contact":      v.get("contact"),
        "email":        v.get("email", ""),
        "created_at":   v["created_at"].strftime("%d %b %Y") if v.get("created_at") else ""
    }


@bp.route("/vehicles")
def vehicles_page():
    return render_template("vehicles.html")


@bp.route("/api/vehicles", methods=["GET"])
def list_vehicles():
    db = get_db()
    q  = request.args.get("q", "").strip()
    query = {}
    if q:
        query = {"$or": [
            {"license_plate": {"$regex": q, "$options": "i"}},
            {"owner_name":    {"$regex": q, "$options": "i"}},
            {"vehicle_type":  {"$regex": q, "$options": "i"}}
        ]}
    vehicles = list(db.vehicles.find(query).sort("created_at", -1).limit(100))
    return jsonify([_serialize(v) for v in vehicles])


@bp.route("/api/vehicles/<vid>", methods=["GET"])
def get_vehicle(vid):
    db = get_db()
    v  = db.vehicles.find_one({"_id": ObjectId(vid)})
    if not v:
        return jsonify({"error": "Vehicle not found"}), 404
    return jsonify(_serialize(v))


@bp.route("/api/vehicles", methods=["POST"])
def create_vehicle():
    db   = get_db()
    data = request.get_json()

    # Check duplicate license plate
    if db.vehicles.find_one({"license_plate": data["license_plate"]}):
        return jsonify({"error": "License plate already registered"}), 409

    vehicle = {
        "license_plate": data["license_plate"].upper().strip(),
        "vehicle_type":  data["vehicle_type"],
        "owner_name":    data["owner_name"],
        "contact":       data["contact"],
        "email":         data.get("email", ""),
        "created_at":    datetime.now()
    }
    res = db.vehicles.insert_one(vehicle)
    return jsonify({"message": "Vehicle registered", "id": str(res.inserted_id)}), 201


@bp.route("/api/vehicles/<vid>", methods=["PUT"])
def update_vehicle(vid):
    db   = get_db()
    data = request.get_json()
    update = {}
    for field in ["vehicle_type", "owner_name", "contact", "email"]:
        if field in data:
            update[field] = data[field]
    if not update:
        return jsonify({"error": "No fields to update"}), 400
    db.vehicles.update_one({"_id": ObjectId(vid)}, {"$set": update})
    return jsonify({"message": "Vehicle updated"})


@bp.route("/api/vehicles/<vid>", methods=["DELETE"])
def delete_vehicle(vid):
    db = get_db()
    active = db.parking_sessions.count_documents(
        {"vehicle_id": ObjectId(vid), "status": "active"})
    if active > 0:
        return jsonify({"error": "Vehicle has an active parking session"}), 400
    db.vehicles.delete_one({"_id": ObjectId(vid)})
    return jsonify({"message": "Vehicle deleted"})


@bp.route("/api/vehicles/<vid>/history")
def vehicle_history(vid):
    db = get_db()
    sessions = list(db.parking_sessions.find(
        {"vehicle_id": ObjectId(vid)},
        {"slot_id": 1, "zone_id": 1, "entry_time": 1,
         "exit_time": 1, "fee": 1, "status": 1}
    ).sort("entry_time", -1).limit(20))

    result = []
    for s in sessions:
        zone = db.parking_zones.find_one({"_id": s.get("zone_id")}, {"zone_name": 1})
        result.append({
            "zone":       zone["zone_name"] if zone else "N/A",
            "entry_time": s["entry_time"].strftime("%d %b %Y %H:%M") if s.get("entry_time") else "N/A",
            "exit_time":  s["exit_time"].strftime("%d %b %Y %H:%M") if s.get("exit_time") else "Still Parked",
            "fee":        s.get("fee", 0),
            "status":     s.get("status")
        })
    return jsonify(result)
