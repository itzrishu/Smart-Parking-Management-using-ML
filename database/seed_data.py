"""
database/seed_data.py
---------------------
Populates MongoDB with realistic sample data for all 6 collections.
Run directly:  python database/seed_data.py
"""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from datetime import datetime, timedelta
import random
from bson import ObjectId
from config import get_db
from database.collections import create_all_collections
from database.indexes import create_all_indexes

random.seed(42)

VEHICLE_SAMPLE_COUNT = 8
SESSION_SAMPLE_COUNT = 20
DETECTION_LOG_SAMPLE_COUNT = 4
PREDICTION_HISTORY_SAMPLE_COUNT = 13

# ─── Helpers ─────────────────────────────────────────────────────────────────
def rdate(days_ago_max=180, days_ago_min=1):
    offset = random.randint(days_ago_min * 24 * 60, days_ago_max * 24 * 60)
    return datetime.now() - timedelta(minutes=offset)

INDIAN_NAMES = [
    "Rahul Sharma", "Priya Patel", "Amit Kumar", "Sneha Verma", "Vikram Singh",
    "Anjali Gupta", "Deepak Rao", "Meera Nair", "Suresh Reddy", "Pooja Joshi",
    "Arjun Mehta", "Kavya Pillai", "Ravi Chopra", "Divya Saxena", "Nikhil Tiwari",
    "Ananya Mishra", "Rohit Bose", "Simran Kaur", "Karan Malhotra", "Nisha Agarwal",
    "Sanjay Dubey", "Rekha Pandey", "Manish Yadav", "Shweta Bhatt", "Akash Thakur",
    "Ritika Desai", "Vinod Jain", "Pallavi Srivastava", "Gaurav Chandra", "Swati Das"
]

PLATES = [
    "PB10AB1234", "DL05CD5678", "MH12EF9012", "KA09GH3456", "UP32IJ7890",
    "TN07KL1234", "RJ14MN5678", "GJ01OP9012", "AP09QR3456", "WB02ST7890",
    "HR26UV1234", "MP09WX5678", "CG04YZ9012", "BR11AB3456", "JH01CD7890",
    "OD02EF1234", "GA08GH5678", "PY04IJ9012", "MN06KL3456", "TR05MN7890",
    "HP03OP1234", "JK01QR5678", "SK01ST9012", "NL01UV3456", "ML07WX7890",
    "MZ01YZ1234", "AR01AB5678", "AS01CD9012", "AN01EF3456", "CH01GH7890"
]

VEHICLE_TYPES = ["Car", "Motorcycle", "SUV", "Van", "Truck", "Bus"]

def seed_zones(db):
    if db.parking_zones.count_documents({}) >= 5:
        print("  [~] Zones already seeded.")
        return list(db.parking_zones.find({}, {"_id": 1}))

    zones = [
        {"zone_name": "Zone-A", "floor": "G",  "total_slots": 5, "rate_per_hour": 30.0, "zone_type": "Regular",     "created_at": datetime.now()},
        {"zone_name": "Zone-B", "floor": "G",  "total_slots": 4, "rate_per_hour": 50.0, "zone_type": "Premium",     "created_at": datetime.now()},
        {"zone_name": "Zone-C", "floor": "1",  "total_slots": 5, "rate_per_hour": 30.0, "zone_type": "Regular",     "created_at": datetime.now()},
        {"zone_name": "Zone-D", "floor": "1",  "total_slots": 3, "rate_per_hour": 20.0, "zone_type": "Handicapped", "created_at": datetime.now()},
        {"zone_name": "Zone-E", "floor": "2",  "total_slots": 4, "rate_per_hour": 60.0, "zone_type": "EV",          "created_at": datetime.now()},
        {"zone_name": "Zone-F", "floor": "2",  "total_slots": 3, "rate_per_hour": 100.0,"zone_type": "VIP",         "created_at": datetime.now()},
    ]
    result = db.parking_zones.insert_many(zones)
    print(f"  [+] Seeded {len(result.inserted_ids)} zones.")
    return [{"_id": oid} for oid in result.inserted_ids]

def seed_slots(db, zones):
    zone_docs = list(db.parking_zones.find({}))
    target_count = sum(zone["total_slots"] for zone in zone_docs)
    if db.parking_slots.count_documents({}) >= target_count:
        print("  [~] Slots already seeded.")
        return list(db.parking_slots.find({}, {"_id": 1, "zone_id": 1, "status": 1}))

    slots = []
    existing_numbers = {
        slot["slot_number"] for slot in db.parking_slots.find({}, {"slot_number": 1})
    }
    for zone in zone_docs:
        total = zone["total_slots"]
        prefix = zone["zone_name"].split("-")[1]
        for i in range(1, total + 1):
            slot_number = f"{prefix}-{i:02d}"
            if slot_number in existing_numbers:
                continue
            status = random.choices(
                ["available", "occupied", "reserved", "maintenance"],
                weights=[50, 30, 15, 5]
            )[0]
            slots.append({
                "slot_number": slot_number,
                "zone_id":     zone["_id"],
                "status":      status,
                "floor":       zone["floor"],
                "vehicle_type": random.choice(VEHICLE_TYPES) if random.random() < 0.3 else None,
                "created_at":  datetime.now()
            })

    result = db.parking_slots.insert_many(slots)
    print(f"  [+] Seeded {len(result.inserted_ids)} slots.")
    return list(db.parking_slots.find({}, {"_id": 1, "zone_id": 1, "status": 1}))

def seed_vehicles(db):
    if db.vehicles.count_documents({}) >= VEHICLE_SAMPLE_COUNT:
        print("  [~] Vehicles already seeded.")
        return list(db.vehicles.find({}, {"_id": 1}))

    vehicles = []
    existing_plates = {
        vehicle["license_plate"] for vehicle in db.vehicles.find({}, {"license_plate": 1})
    }
    for i in range(VEHICLE_SAMPLE_COUNT):
        if PLATES[i] in existing_plates:
            continue
        vehicles.append({
            "license_plate": PLATES[i],
            "vehicle_type":  random.choice(VEHICLE_TYPES),
            "owner_name":    INDIAN_NAMES[i],
            "contact":       f"9{random.randint(100000000, 999999999)}",
            "email":         f"{INDIAN_NAMES[i].split()[0].lower()}{i}@email.com",
            "created_at":    rdate(365, 30)
        })
    result = db.vehicles.insert_many(vehicles)
    print(f"  [+] Seeded {len(result.inserted_ids)} vehicles.")
    return [{"_id": oid} for oid in result.inserted_ids]

def seed_sessions(db, vehicles, slots, zones):
    existing_count = db.parking_sessions.count_documents({})
    if existing_count >= SESSION_SAMPLE_COUNT:
        print("  [~] Sessions already seeded.")
        return

    vehicle_ids = [v["_id"] for v in list(db.vehicles.find({}, {"_id": 1}))]
    zone_docs   = list(db.parking_zones.find({}))
    slots_by_zone = {}
    for slot in slots:
        slots_by_zone.setdefault(slot["zone_id"], []).append(slot["_id"])

    sessions = []
    for _ in range(SESSION_SAMPLE_COUNT - existing_count):
        zone = random.choice(zone_docs)
        zone_slots = slots_by_zone.get(zone["_id"], [])
        if not zone_slots:
            continue
        entry = rdate(180, 1)
        duration_hours = round(random.uniform(0.5, 8.0), 2)
        exit_time = entry + timedelta(hours=duration_hours)
        completed = exit_time < datetime.now()
        fee = round(zone["rate_per_hour"] * duration_hours, 2) if completed else None

        sessions.append({
            "vehicle_id":    random.choice(vehicle_ids),
            "slot_id":       random.choice(zone_slots),
            "zone_id":       zone["_id"],
            "entry_time":    entry,
            "exit_time":     exit_time if completed else None,
            "duration_hours": duration_hours if completed else None,
            "fee":           fee,
            "payment_status": random.choice(["paid", "paid", "pending", "waived"]) if completed else "pending",
            "status":        "completed" if completed else "active",
            "created_at":    entry
        })

    result = db.parking_sessions.insert_many(sessions)
    print(f"  [+] Seeded {len(result.inserted_ids)} sessions.")

def seed_detection_logs(db):
    existing_count = db.detection_logs.count_documents({})
    if existing_count >= DETECTION_LOG_SAMPLE_COUNT:
        print("  [~] Detection logs already seeded.")
        return

    logs = []
    existing_filenames = {
        log["filename"] for log in db.detection_logs.find({}, {"filename": 1})
    }
    for i in range(1, DETECTION_LOG_SAMPLE_COUNT + 1):
        filename = f"parking_lot_{i}.jpg"
        if filename in existing_filenames:
            continue
        ts = rdate(30, 1)
        count = random.randint(0, 20)
        logs.append({
            "filename":       filename,
            "detected_count": count,
            "timestamp":      ts,
            "source_type":    "image",
            "confidence_avg": round(random.uniform(0.70, 0.98), 3),
            "annotated_path": f"static/uploads/annotated_parking_lot_{i+1}.jpg",
            "raw_detections": [
                {"class": "car", "confidence": round(random.uniform(0.75, 0.99), 3),
                 "bbox": [random.randint(0,500), random.randint(0,400),
                          random.randint(50,150), random.randint(40,100)]}
                for _ in range(count)
            ]
        })
    result = db.detection_logs.insert_many(logs)
    print(f"  [+] Seeded {len(result.inserted_ids)} detection logs.")

def seed_prediction_history(db):
    existing_count = db.prediction_history.count_documents({})
    if existing_count >= PREDICTION_HISTORY_SAMPLE_COUNT:
        print("  [~] Prediction history already seeded.")
        return

    zone_ids = [z["_id"] for z in list(db.parking_zones.find({}, {"_id": 1}))]
    preds = []
    for _ in range(PREDICTION_HISTORY_SAMPLE_COUNT - existing_count):
        preds.append({
            "predicted_at":       rdate(30, 1),
            "zone_id":            random.choice(zone_ids),
            "hour":               random.randint(6, 22),
            "day_of_week":        random.randint(0, 6),
            "predicted_available": random.randint(0, 20),
            "confidence":         round(random.uniform(0.70, 0.95), 3),
            "actual_available":   random.randint(0, 20)
        })
    result = db.prediction_history.insert_many(preds)
    print(f"  [+] Seeded {len(result.inserted_ids)} prediction history records.")


def run_seed():
    print("\n[Seeder] Connecting to MongoDB...")
    db = get_db()

    print("[Seeder] Setting up collections & indexes...")
    create_all_collections(db)
    create_all_indexes(db)

    print("[Seeder] Seeding data...")
    zones    = seed_zones(db)
    slots    = seed_slots(db, zones)
    vehicles = seed_vehicles(db)
    seed_sessions(db, vehicles, slots, zones)
    seed_detection_logs(db)
    seed_prediction_history(db)

    print("\n[Seeder] ✅ Database seeded successfully!\n")

if __name__ == "__main__":
    run_seed()
