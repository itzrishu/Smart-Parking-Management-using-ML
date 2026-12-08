"""
app.py – Main Flask Application
Smart Parking Management & Availability Prediction System
LPU CSE494 – CA2
"""
import os
from datetime import datetime, timezone
from flask import Flask, render_template, jsonify
from config import (SECRET_KEY, DEBUG, PORT, UPLOAD_FOLDER,
                    MAX_CONTENT_LENGTH, get_db, test_connection)
from database.collections import create_all_collections
from database.indexes import create_all_indexes
from database.seed_data import run_seed

# ─── Create App ───────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key           = SECRET_KEY
app.config["UPLOAD_FOLDER"]      = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

# ─── Register Blueprints ──────────────────────────────────────────────────────
from routes.dashboard import bp as dashboard_bp
from routes.zones      import bp as zones_bp
from routes.vehicles   import bp as vehicles_bp
from routes.parking    import bp as parking_bp
from routes.sessions   import bp as sessions_bp
from routes.vision     import bp as vision_bp
from routes.ml         import bp as ml_bp
from routes.analytics  import bp as analytics_bp
from routes.explorer   import bp as explorer_bp

app.register_blueprint(dashboard_bp)
app.register_blueprint(zones_bp)
app.register_blueprint(vehicles_bp)
app.register_blueprint(parking_bp)
app.register_blueprint(sessions_bp)
app.register_blueprint(vision_bp)
app.register_blueprint(ml_bp)
app.register_blueprint(analytics_bp)
app.register_blueprint(explorer_bp)

# Docs route (simple render)
@app.route("/docs")
def docs():
    return render_template("docs.html")


@app.route("/health")
def health():
    """Expose application and database readiness for monitoring systems."""
    database_ok = test_connection()
    return jsonify({
        "status": "ok" if database_ok else "degraded",
        "application": "ok",
        "database": "ok" if database_ok else "unavailable",
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }), 200 if database_ok else 503

# ─── Error Handlers ───────────────────────────────────────────────────────────
@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Route not found", "code": 404}), 404

@app.errorhandler(500)
def server_error(e):
    return jsonify({"error": "Internal server error", "detail": str(e)}), 500

# ─── Startup ──────────────────────────────────────────────────────────────────
def initialize():
    """Run once at startup: ensure DB, collections, indexes, seed."""
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(os.path.join("ml", "models"), exist_ok=True)

    if not test_connection():
        print("\n⚠️  WARNING: Cannot connect to MongoDB at startup.")
        print("   Make sure MongoDB is running (mongod).\n")
        return

    db = get_db()
    print("[Init] Creating collections and indexes...")
    create_all_collections(db)
    create_all_indexes(db)

    # Only seed if DB is empty
    if db.vehicles.count_documents({}) == 0:
        print("[Init] Database empty – seeding sample data...")
        run_seed()

    print("[Init] ✅ Ready!\n")

# ─── Main ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  🚗  Smart Parking Management System")
    print("  LPU CSE494 – Intelligent NoSQL Databases – CA2")
    print("=" * 60)
    initialize()
    print(f"  🌐  Running at: http://localhost:{PORT}\n")
    app.run(debug=DEBUG, host="0.0.0.0", port=PORT)
