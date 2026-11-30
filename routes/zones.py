"""
routes/zones.py – Parking Zones CRUD
"""
from flask import Blueprint, request, jsonify, render_template
from bson import ObjectId
from datetime import datetime
from config import get_db

bp = Blueprint("zones", __name__)


def _serialize(z):
    return {
        "id":           str(z["_id"]),
        "zone_name":    z.get("zone_name"),
        "floor":        z.get("floor"),
        "total_slots":  z.get("total_slots"),
        "rate_per_hour":z.get("rate_per_hour"),
        "zone_type":    z.get("zone_type"),
        "created_at":   z["created_at"].strftime("%d %b %Y") if z.get("created_at") else ""
    }


@bp.route("/zones")
def zones_page():
    return render_template("zones.html")


@bp.route("/api/zones", methods=["GET"])
def list_zones():
    db = get_db()
    zones = list(db.parking_zones.find({}))

    # Enrich with slot counts
    result = []
    for z in zones:
        d = _serialize(z)
        d["available_slots"] = db.parking_slots.count_documents(
            {"zone_id": z["_id"], "status": "available"})
        d["occupied_slots"]  = db.parking_slots.count_documents(
            {"zone_id": z["_id"], "status": "occupied"})
        result.append(d)
    return jsonify(result)


@bp.route("/api/zones/<zone_id>", methods=["GET"])
def get_zone(zone_id):
    db = get_db()
    z = db.parking_zones.find_one({"_id": ObjectId(zone_id)})
    if not z:
        return jsonify({"error": "Zone not found"}), 404
    return jsonify(_serialize(z))


@bp.route("/api/zones", methods=["POST"])
def create_zone():
    db   = get_db()
    data = request.get_json()
    zone = {
        "zone_name":    data["zone_name"],
        "floor":        data["floor"],
        "total_slots":  int(data["total_slots"]),
        "rate_per_hour":float(data["rate_per_hour"]),
        "zone_type":    data.get("zone_type", "Regular"),
        "created_at":   datetime.now()
    }
    res = db.parking_zones.insert_one(zone)
    return jsonify({"message": "Zone created", "id": str(res.inserted_id)}), 201


@bp.route("/api/zones/<zone_id>", methods=["PUT"])
def update_zone(zone_id):
    db   = get_db()
    data = request.get_json()
    update = {}
    for field in ["zone_name", "floor", "rate_per_hour", "zone_type"]:
        if field in data:
            update[field] = data[field]
    if "total_slots" in data:
        update["total_slots"] = int(data["total_slots"])
    if not update:
        return jsonify({"error": "No fields to update"}), 400
    db.parking_zones.update_one({"_id": ObjectId(zone_id)}, {"$set": update})
    return jsonify({"message": "Zone updated"})


@bp.route("/api/zones/<zone_id>", methods=["DELETE"])
def delete_zone(zone_id):
    db = get_db()
    slot_count = db.parking_slots.count_documents({"zone_id": ObjectId(zone_id)})
    if slot_count > 0:
        return jsonify({"error": f"Cannot delete — {slot_count} slots assigned to this zone"}), 400
    db.parking_zones.delete_one({"_id": ObjectId(zone_id)})
    return jsonify({"message": "Zone deleted"})
