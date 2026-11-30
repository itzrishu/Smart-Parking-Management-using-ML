"""
vision/detector.py
------------------
Vehicle detection using OpenCV + YOLOv8 (ultralytics).
Falls back to HOG-based car detection if ultralytics is unavailable.
"""
import os
import cv2
import numpy as np
from datetime import datetime

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False

# YOLO vehicle class IDs (COCO dataset)
VEHICLE_CLASSES = {
    2:  "car",
    3:  "motorcycle",
    5:  "bus",
    7:  "truck",
    1:  "bicycle"
}

_model = None   # Lazy-loaded YOLO model


def _get_model():
    global _model
    if _model is None and YOLO_AVAILABLE:
        try:
            _model = YOLO("yolov8n.pt")   # nano model — auto-downloaded
        except Exception as e:
            print(f"[YOLO] Model load error: {e}")
    return _model


def detect_vehicles_yolo(image_path, conf_threshold=0.40):
    """
    Run YOLOv8 inference on an image.
    Returns list of detection dicts and an annotated image (numpy array).
    """
    model = _get_model()
    if model is None:
        return [], None

    img = cv2.imread(image_path)
    if img is None:
        return [], None

    results = model(img, conf=conf_threshold, verbose=False)
    detections = []

    for r in results:
        for box in r.boxes:
            cls_id = int(box.cls[0])
            if cls_id not in VEHICLE_CLASSES:
                continue
            conf = float(box.conf[0])
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            label = VEHICLE_CLASSES[cls_id]

            detections.append({
                "class":      label,
                "confidence": round(conf, 3),
                "bbox":       [x1, y1, x2 - x1, y2 - y1]
            })

            # Draw bounding box
            color = (0, 255, 80)
            cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
            cv2.putText(
                img,
                f"{label} {conf:.0%}",
                (x1, max(y1 - 10, 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                color,
                2
            )

    # Overlay count
    cv2.putText(
        img,
        f"Vehicles: {len(detections)}",
        (15, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.0,
        (255, 255, 255),
        2
    )

    return detections, img


def detect_vehicles_hog(image_path):
    """
    Fallback HOG + SVM car detection when YOLO is unavailable.
    Uses OpenCV's built-in car cascade classifier.
    """
    img = cv2.imread(image_path)
    if img is None:
        return [], None

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)

    # Try car cascade (may not be available in all OpenCV builds)
    detections = []
    cascade_paths = [
        cv2.data.haarcascades + "haarcascade_car.xml",
        cv2.data.haarcascades + "haarcascade_fullbody.xml"
    ]

    cascade = None
    for cp in cascade_paths:
        if os.path.exists(cp):
            cascade = cv2.CascadeClassifier(cp)
            break

    if cascade is not None and not cascade.empty():
        rects = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=3,
                                         minSize=(50, 50))
        for (x, y, w, h) in rects:
            detections.append({
                "class": "vehicle",
                "confidence": 0.75,
                "bbox": [int(x), int(y), int(w), int(h)]
            })
            cv2.rectangle(img, (x, y), (x + w, y + h), (0, 200, 100), 2)
            cv2.putText(img, "vehicle", (x, y - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 100), 2)
    else:
        # Last resort: simple motion / contour-based approximation
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if 3000 < area < 50000:
                x, y, w, h = cv2.boundingRect(cnt)
                asp = w / h
                if 1.0 < asp < 3.5:
                    detections.append({
                        "class": "vehicle (est.)",
                        "confidence": 0.55,
                        "bbox": [int(x), int(y), int(w), int(h)]
                    })
                    cv2.rectangle(img, (x, y), (x + w, y + h), (100, 180, 255), 2)

    cv2.putText(img, f"Vehicles: {len(detections)}", (15, 35),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)

    return detections, img


def process_image(image_path, save_dir="static/uploads"):
    """
    Main entry point. Runs YOLO if available, else HOG fallback.
    Saves annotated image to save_dir.
    Returns detection result dict.
    """
    if YOLO_AVAILABLE:
        detections, annotated = detect_vehicles_yolo(image_path)
        method = "YOLOv8-nano"
    else:
        detections, annotated = detect_vehicles_hog(image_path)
        method = "HOG-Cascade (fallback)"

    annotated_path = None
    if annotated is not None:
        fname  = "annotated_" + os.path.basename(image_path)
        a_path = os.path.join(save_dir, fname)
        cv2.imwrite(a_path, annotated)
        annotated_path = a_path

    avg_conf = round(
        float(np.mean([d["confidence"] for d in detections])) if detections else 0.0,
        3
    )

    return {
        "detected_count": len(detections),
        "confidence_avg": avg_conf,
        "detections":     detections,
        "annotated_path": annotated_path,
        "method":         method,
        "timestamp":      datetime.now()
    }
