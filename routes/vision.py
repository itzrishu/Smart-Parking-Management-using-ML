"""
routes/vision.py – Computer Vision (Upload + Detect)
"""
import os
from flask import Blueprint, request, jsonify, render_template, current_app
from datetime import datetime
from werkzeug.utils import secure_filename
from config import get_db
from vision.detector import process_image

bp = Blueprint("vision", __name__)

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "bmp", "webp", "mp4", "avi", "mov"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@bp.route("/vision")
def vision_page():
    return render_template("vision.html")


@bp.route("/api/vision/detect", methods=["POST"])
def detect():
    db = get_db()

    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Unsupported file type"}), 400

    # Save uploaded file
    fname     = secure_filename(file.filename)
    ts        = datetime.now().strftime("%Y%m%d_%H%M%S_")
    fname     = ts + fname
    upload_dir= current_app.config.get("UPLOAD_FOLDER", "static/uploads")
    os.makedirs(upload_dir, exist_ok=True)
    filepath  = os.path.join(upload_dir, fname)
    file.save(filepath)

    ext         = fname.rsplit(".", 1)[1].lower()
    source_type = "video" if ext in {"mp4", "avi", "mov"} else "image"

    if source_type == "video":
        # Extract first frame
        import cv2
        cap = cv2.VideoCapture(filepath)
        ret, frame = cap.read()
        cap.release()
        if ret:
            frame_path = filepath.replace(f".{ext}", "_frame.jpg")
            cv2.imwrite(frame_path, frame)
            result = process_image(frame_path, upload_dir)
        else:
            return jsonify({"error": "Could not read video frame"}), 400
    else:
        result = process_image(filepath, upload_dir)

    # Persist to MongoDB
    log = {
        "filename":       fname,
        "detected_count": result["detected_count"],
        "timestamp":      result["timestamp"],
        "source_type":    source_type,
        "confidence_avg": result["confidence_avg"],
        "annotated_path": result.get("annotated_path", ""),
        "raw_detections": result.get("detections", []),
        "method":         result.get("method", "unknown")
    }
    res = db.detection_logs.insert_one(log)

    # Build public URL for annotated image
    ann_path = result.get("annotated_path", "")
    ann_url  = "/" + ann_path.replace("\\", "/") if ann_path else None

    return jsonify({
        "log_id":          str(res.inserted_id),
        "detected_count":  result["detected_count"],
        "confidence_avg":  result["confidence_avg"],
        "method":          result.get("method"),
        "annotated_image": ann_url,
        "detections":      result.get("detections", [])[:20],   # first 20
        "source_type":     source_type
    })


@bp.route("/api/vision/logs")
def detection_logs():
    db   = get_db()
    logs = list(db.detection_logs.find(
        {},
        {"filename": 1, "detected_count": 1, "timestamp": 1,
         "source_type": 1, "confidence_avg": 1, "method": 1}
    ).sort("timestamp", -1).limit(30))

    return jsonify([{
        "id":             str(l["_id"]),
        "filename":       l.get("filename"),
        "detected_count": l.get("detected_count"),
        "timestamp":      l["timestamp"].strftime("%d %b %Y %H:%M") if l.get("timestamp") else "",
        "source_type":    l.get("source_type"),
        "confidence_avg": l.get("confidence_avg"),
        "method":         l.get("method", "")
    } for l in logs])
