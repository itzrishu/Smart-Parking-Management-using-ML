"""
ml/predictor.py
---------------
Random Forest Classifier for predicting parking slot availability.
Trains on historical parking_sessions data from MongoDB.
"""
import os
import joblib
import numpy as np
from datetime import datetime
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
from ml.feature_engineering import extract_features, build_prediction_input

MODEL_PATH = os.path.join("ml", "models", "parking_rf_model.pkl")
META_PATH  = os.path.join("ml", "models", "parking_rf_meta.pkl")
MODEL_VERSION = 2

os.makedirs(os.path.join("ml", "models"), exist_ok=True)


def train_model(db):
    """
    Train a Random Forest classifier on MongoDB parking session data.
    Returns a dict with accuracy and report.
    """
    X, y, feature_cols, availability_by_zone = extract_features(db)

    if X is None or len(X) < 10:
        sample_count = 0 if X is None else len(X)
        raise ValueError(
            f"At least 10 completed MongoDB occupancy observations are required; found {sample_count}."
        )

    class_counts = np.bincount(y.astype(int))
    if len(class_counts) < 2 or np.count_nonzero(class_counts) < 2 or class_counts.min() < 2:
        raise ValueError(
            "Historical sessions must include at least two free and two occupied observations."
        )

    # Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    # Train
    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=8,
        min_samples_split=4,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )
    model.fit(X_train, y_train)

    # Evaluate
    y_pred   = model.predict(X_test)
    accuracy = round(float(accuracy_score(y_test, y_pred)) * 100, 2)
    report   = classification_report(y_test, y_pred, output_dict=True)

    # Feature importances
    importances = dict(zip(feature_cols, model.feature_importances_.tolist()))

    # Persist
    joblib.dump(model, MODEL_PATH)
    meta = {
        "accuracy":         accuracy,
        "feature_cols":     feature_cols,
        "importances":      importances,
        "trained_at":       datetime.now().isoformat(),
        "n_samples":        int(len(X)),
        "n_estimators":     150,
        "model_version":    MODEL_VERSION,
        "target":           "parking occupancy",
        "availability_by_zone": availability_by_zone,
        "training_source":  "MongoDB parking_sessions",
        "report":           report
    }
    joblib.dump(meta, META_PATH)

    return meta


def predict(hour, day_of_week, month, zone_index):
    """
    Predict whether a zone is likely free or occupied at the requested time.
    """
    if not is_model_trained():
        return None, None, "Model not trained yet. Please train the model first."

    model = joblib.load(MODEL_PATH)
    meta = get_model_meta()

    X = build_prediction_input(hour, day_of_week, month, zone_index)
    pred        = int(model.predict(X)[0])
    proba       = model.predict_proba(X)[0]
    confidence  = round(float(max(proba)) * 100, 2)

    label = "Occupied parking expected" if pred == 1 else "Free parking expected"
    return pred, confidence, label, meta


def get_model_meta():
    """Return metadata of the trained model, or None if not trained."""
    if not os.path.exists(META_PATH):
        return None
    meta = joblib.load(META_PATH)
    return meta if meta.get("model_version") == MODEL_VERSION else None


def is_model_trained():
    return os.path.exists(MODEL_PATH) and get_model_meta() is not None
