"""
database/collections.py
-----------------------
Defines all 6 MongoDB collections with JSON Schema validation.
Call `create_all_collections(db)` once at startup.
"""

VEHICLES_SCHEMA = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["license_plate", "vehicle_type", "owner_name", "contact", "created_at"],
        "properties": {
            "license_plate": {
                "bsonType": "string",
                "description": "Unique vehicle registration number – required"
            },
            "vehicle_type": {
                "bsonType": "string",
                "enum": ["Car", "Motorcycle", "Truck", "Bus", "Van", "SUV"],
                "description": "Type of vehicle – required"
            },
            "owner_name": {
                "bsonType": "string",
                "minLength": 2,
                "description": "Full name of the owner – required"
            },
            "contact": {
                "bsonType": "string",
                "pattern": "^[0-9]{10}$",
                "description": "10-digit phone number – required"
            },
            "email": {
                "bsonType": "string",
                "description": "Owner email (optional)"
            },
            "created_at": {
                "bsonType": "date",
                "description": "Record creation timestamp – required"
            }
        }
    }
}

PARKING_ZONES_SCHEMA = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["zone_name", "floor", "total_slots", "rate_per_hour", "zone_type", "created_at"],
        "properties": {
            "zone_name": {
                "bsonType": "string",
                "description": "Zone label (e.g. Zone-A) – required"
            },
            "floor": {
                "bsonType": "string",
                "description": "Floor identifier (e.g. G, 1, 2) – required"
            },
            "total_slots": {
                "bsonType": "int",
                "minimum": 1,
                "description": "Total number of slots in zone – required"
            },
            "rate_per_hour": {
                "bsonType": "double",
                "minimum": 0,
                "description": "Parking fee per hour (INR) – required"
            },
            "zone_type": {
                "bsonType": "string",
                "enum": ["Regular", "Premium", "Handicapped", "EV", "VIP"],
                "description": "Zone category – required"
            },
            "created_at": {
                "bsonType": "date"
            }
        }
    }
}

PARKING_SLOTS_SCHEMA = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["slot_number", "zone_id", "status", "floor", "created_at"],
        "properties": {
            "slot_number": {
                "bsonType": "string",
                "description": "Unique slot identifier (e.g. A-01) – required"
            },
            "zone_id": {
                "bsonType": "objectId",
                "description": "Reference to parking_zones – required"
            },
            "status": {
                "bsonType": "string",
                "enum": ["available", "occupied", "reserved", "maintenance"],
                "description": "Current slot status – required"
            },
            "floor": {
                "bsonType": "string",
                "description": "Floor (G, 1, 2, etc.) – required"
            },
            "vehicle_type": {
                "bsonType": ["string", "null"],
                "description": "Preferred vehicle type for slot (optional)"
            },
            "created_at": {
                "bsonType": "date"
            }
        }
    }
}

PARKING_SESSIONS_SCHEMA = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["vehicle_id", "slot_id", "zone_id", "entry_time", "status", "created_at"],
        "properties": {
            "vehicle_id": {
                "bsonType": "objectId",
                "description": "Reference to vehicles – required"
            },
            "slot_id": {
                "bsonType": "objectId",
                "description": "Reference to parking_slots – required"
            },
            "zone_id": {
                "bsonType": "objectId",
                "description": "Reference to parking_zones – required"
            },
            "entry_time": {
                "bsonType": "date",
                "description": "Timestamp of vehicle entry – required"
            },
            "exit_time": {
                "bsonType": ["date", "null"],
                "description": "Timestamp of vehicle exit (null if still parked)"
            },
            "fee": {
                "bsonType": ["double", "int", "null"],
                "minimum": 0,
                "description": "Total parking fee (INR)"
            },
            "payment_status": {
                "bsonType": "string",
                "enum": ["pending", "paid", "waived"],
                "description": "Payment status"
            },
            "status": {
                "bsonType": "string",
                "enum": ["active", "completed"],
                "description": "Session status – required"
            },
            "created_at": {
                "bsonType": "date"
            }
        }
    }
}

DETECTION_LOGS_SCHEMA = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["filename", "detected_count", "timestamp", "source_type"],
        "properties": {
            "filename": {
                "bsonType": "string",
                "description": "Uploaded file name – required"
            },
            "detected_count": {
                "bsonType": "int",
                "minimum": 0,
                "description": "Number of vehicles detected – required"
            },
            "timestamp": {
                "bsonType": "date",
                "description": "Detection timestamp – required"
            },
            "source_type": {
                "bsonType": "string",
                "enum": ["image", "video"],
                "description": "Type of uploaded file – required"
            },
            "confidence_avg": {
                "bsonType": "double",
                "description": "Average detection confidence"
            },
            "annotated_path": {
                "bsonType": "string",
                "description": "Path to annotated output image"
            },
            "raw_detections": {
                "bsonType": "array",
                "description": "List of individual bounding box detections"
            }
        }
    }
}

PREDICTION_HISTORY_SCHEMA = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["predicted_at", "zone_id", "hour", "day_of_week", "predicted_available", "confidence"],
        "properties": {
            "predicted_at": {
                "bsonType": "date",
                "description": "Timestamp of prediction – required"
            },
            "zone_id": {
                "bsonType": "objectId",
                "description": "Zone for which prediction was made – required"
            },
            "hour": {
                "bsonType": "int",
                "minimum": 0,
                "maximum": 23,
                "description": "Hour of day for prediction – required"
            },
            "day_of_week": {
                "bsonType": "int",
                "minimum": 0,
                "maximum": 6,
                "description": "Day of week (0=Mon, 6=Sun) – required"
            },
            "predicted_available": {
                "bsonType": "int",
                "minimum": 0,
                "description": "Predicted available slot count – required"
            },
            "confidence": {
                "bsonType": "double",
                "minimum": 0,
                "maximum": 1,
                "description": "Model confidence score – required"
            },
            "actual_available": {
                "bsonType": ["int", "null"],
                "description": "Actual available count (filled in retrospect)"
            }
        }
    }
}


def create_all_collections(db):
    """
    Create all 6 collections with JSON Schema validation.
    Skips creation if the collection already exists.
    """
    existing = db.list_collection_names()

    collections = {
        "vehicles":           VEHICLES_SCHEMA,
        "parking_zones":      PARKING_ZONES_SCHEMA,
        "parking_slots":      PARKING_SLOTS_SCHEMA,
        "parking_sessions":   PARKING_SESSIONS_SCHEMA,
        "detection_logs":     DETECTION_LOGS_SCHEMA,
        "prediction_history": PREDICTION_HISTORY_SCHEMA,
    }

    for name, schema in collections.items():
        if name not in existing:
            db.create_collection(name, validator=schema)
            print(f"  [+] Created collection: {name}")
        else:
            # Update validator on existing collection
            db.command("collMod", name, validator=schema)
            print(f"  [~] Updated validator: {name}")

    print("  [OK] All collections ready.")
