"""
routes/ml.py – Machine Learning Prediction Routes
"""
from flask import Blueprint, request, jsonify, render_template
from bson import ObjectId
from datetime import datetime
from config import get_db
from ml.predictor import train_model, predict, get_model_meta, is_model_trained

bp = Blueprint("ml", __name__)


@bp.route("/ml-predict")
def ml_page():
    return render_template("ml_predict.html")


@bp.route("/api/ml/train", methods=["POST"])
def train():
    db = get_db()
    try:
        meta = train_model(db)
        return jsonify({
            "message":      "Model trained successfully",
            "accuracy":     meta["accuracy"],
            "n_samples":    meta["n_samples"],
            "trained_at":   meta["trained_at"],
            "importances":  meta["importances"],
            "training_source": meta["training_source"]
        })
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@bp.route("/api/ml/predict", methods=["POST"])
def make_prediction():
    db   = get_db()
    data = request.get_json(silent=True) or {}

    if not is_model_trained():
        return jsonify({"error": "Model not trained. Please train first."}), 400

    try:
        hour       = int(data.get("hour", datetime.now().hour))
        dow        = int(data.get("day_of_week", datetime.now().weekday()))
        month      = int(data.get("month", datetime.now().month))
        zone_index = int(data.get("zone_index", 0))
        zones = list(db.parking_zones.find({}).sort("zone_name", 1))
        if not 0 <= hour <= 23 or not 0 <= dow <= 6 or not 1 <= month <= 12:
            return jsonify({"error": "Hour, day, or month is outside the valid range."}), 400
        if not 0 <= zone_index < len(zones):
            return jsonify({"error": "Select a valid parking zone."}), 400

        zone = zones[zone_index]

        pred_class, confidence, label, meta = predict(
            hour, dow, month, zone_index)

        zone_baselines = meta["availability_by_zone"].get(str(zone_index), {})
        if str(pred_class) not in zone_baselines:
            return jsonify({"error": "There is not enough occupancy history for this zone."}), 400
        estimated_available = max(0, min(
            int(zone["total_slots"]),
            round(zone_baselines[str(pred_class)])
        ))
        zone_name = zone["zone_name"]

        # Save to prediction_history
        if zones and zone_index < len(zones):
            db.prediction_history.insert_one({
                "predicted_at":        datetime.now(),
                "zone_id":             zones[zone_index]["_id"],
                "hour":                hour,
                "day_of_week":         dow,
                "month":               month,
                "predicted_available": estimated_available,
                "confidence":          round(confidence / 100, 3),
                "actual_available":    None
            })

        return jsonify({
            "prediction_class":    pred_class,
            "label":               label,
            "confidence":          confidence,
            "estimated_available": estimated_available,
            "zone":                zone_name,
            "model_accuracy":      meta["accuracy"],
            "input": {
                "hour": hour, "day_of_week": dow, "month": month,
                "zone": zone_name
            }
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@bp.route("/api/ml/model-info")
def model_info():
    meta = get_model_meta()
    if not meta:
        return jsonify({"trained": False})
    return jsonify({
        "trained":      True,
        "accuracy":     meta.get("accuracy"),
        "n_samples":    meta.get("n_samples"),
        "n_estimators": meta.get("n_estimators"),
        "trained_at":   meta.get("trained_at"),
        "importances":  meta.get("importances"),
        "feature_cols": meta.get("feature_cols"),
        "training_source": meta.get("training_source"),
        "target":       meta.get("target")
    })


@bp.route("/api/ml/history")
def prediction_history():
    db    = get_db()
    preds = list(db.prediction_history.find(
        {},
        {"predicted_at": 1, "zone_id": 1, "hour": 1,
         "day_of_week": 1, "predicted_available": 1,
         "confidence": 1, "actual_available": 1}
    ).sort("predicted_at", -1).limit(20))

    zone_ids = [p.get("zone_id") for p in preds if p.get("zone_id")]
    zones    = {str(z["_id"]): z["zone_name"]
                for z in db.parking_zones.find({"_id": {"$in": zone_ids}}, {"zone_name": 1})}

    return jsonify([{
        "predicted_at":       p["predicted_at"].strftime("%d %b %Y %H:%M") if p.get("predicted_at") else "",
        "zone":               zones.get(str(p.get("zone_id")), "N/A"),
        "hour":               p.get("hour"),
        "day_of_week":        p.get("day_of_week"),
        "predicted_available":p.get("predicted_available"),
        "confidence":         round((p.get("confidence") or 0) * 100, 1),
        "actual_available":   p.get("actual_available")
    } for p in preds])
