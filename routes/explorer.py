"""
routes/explorer.py – Database Explorer (collections, schema, aggregation outputs)
"""
from flask import Blueprint, jsonify, render_template
from bson import ObjectId
from config import get_db
from database.aggregations import PIPELINE_REGISTRY, PIPELINE_DESCRIPTIONS, run_pipeline
from database.collections import (
    VEHICLES_SCHEMA, PARKING_ZONES_SCHEMA, PARKING_SLOTS_SCHEMA,
    PARKING_SESSIONS_SCHEMA, DETECTION_LOGS_SCHEMA, PREDICTION_HISTORY_SCHEMA
)

bp = Blueprint("explorer", __name__)

SCHEMA_MAP = {
    "vehicles":           VEHICLES_SCHEMA,
    "parking_zones":      PARKING_ZONES_SCHEMA,
    "parking_slots":      PARKING_SLOTS_SCHEMA,
    "parking_sessions":   PARKING_SESSIONS_SCHEMA,
    "detection_logs":     DETECTION_LOGS_SCHEMA,
    "prediction_history": PREDICTION_HISTORY_SCHEMA,
}


def _bson_to_dict(doc):
    """Recursively convert ObjectId/datetime to string for JSON serialization."""
    import datetime
    if isinstance(doc, list):
        return [_bson_to_dict(d) for d in doc]
    if isinstance(doc, dict):
        return {k: _bson_to_dict(v) for k, v in doc.items()}
    if isinstance(doc, ObjectId):
        return str(doc)
    if isinstance(doc, datetime.datetime):
        return doc.strftime("%d %b %Y %H:%M")
    return doc


@bp.route("/explorer")
def explorer_page():
    return render_template("explorer.html")


@bp.route("/api/explorer/collections")
def collections_info():
    db = get_db()
    result = []
    for name in SCHEMA_MAP.keys():
        count   = db[name].count_documents({})
        indexes = list(db[name].index_information().keys())
        result.append({
            "name":    name,
            "count":   count,
            "indexes": indexes
        })
    return jsonify(result)


@bp.route("/api/explorer/sample/<collection>")
def sample_docs(collection):
    if collection not in SCHEMA_MAP:
        return jsonify({"error": "Unknown collection"}), 404
    db   = get_db()
    docs = list(db[collection].find({}).limit(3))
    return jsonify(_bson_to_dict(docs))


@bp.route("/api/explorer/schema/<collection>")
def get_schema(collection):
    schema = SCHEMA_MAP.get(collection)
    if not schema:
        return jsonify({"error": "Unknown collection"}), 404
    return jsonify(schema)


@bp.route("/api/explorer/pipelines")
def list_pipelines():
    return jsonify([
        {"name": name, "description": PIPELINE_DESCRIPTIONS.get(name, "")}
        for name in PIPELINE_REGISTRY.keys()
    ])


@bp.route("/api/explorer/pipeline/<name>")
def run_pipeline_route(name):
    if name not in PIPELINE_REGISTRY:
        return jsonify({"error": "Unknown pipeline"}), 404
    db      = get_db()
    results = run_pipeline(db, name)
    return jsonify({
        "pipeline":    name,
        "description": PIPELINE_DESCRIPTIONS.get(name, ""),
        "count":       len(results),
        "results":     _bson_to_dict(results[:10])  # first 10 for display
    })


@bp.route("/api/explorer/indexes/<collection>")
def collection_indexes(collection):
    if collection not in SCHEMA_MAP:
        return jsonify({"error": "Unknown collection"}), 404
    db      = get_db()
    indexes = db[collection].index_information()
    result  = []
    for name, info in indexes.items():
        result.append({
            "name":   name,
            "key":    info.get("key"),
            "unique": info.get("unique", False),
            "sparse": info.get("sparse", False),
            "expireAfterSeconds": info.get("expireAfterSeconds")
        })
    return jsonify(result)
