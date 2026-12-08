# Smart Parking, Made Simpler

Manage parking from one dashboard: assign slots as vehicles arrive, calculate fees when they leave, and see which zones are busy. Built with Flask and MongoDB, with OpenCV/YOLO vehicle detection and a Random Forest availability forecast.

**At a glance:** parking and vehicle management · live analytics · computer vision · MongoDB-backed history


## DevOps Extension

This repository now includes a DevOps implementation around the existing application: Terraform AWS infrastructure, Ansible deployment roles, standalone Puppet manifests, Nagios Core/NRPE checks, and a live Flask/MongoDB health panel. Start with the [DevOps lab guide](devops/README.md) for step-by-step installation and demonstrations. The [DevOps project report](devops/PROJECT_REPORT.md) includes the university submission sections and clearly identifies tests that still need to be run on your own Linux hosts.

## Features

- Dashboard metrics for total, occupied, available, reserved, and maintenance slots.
- MongoDB-backed CRUD for zones, slots, vehicles, and parking sessions.
- Vehicle entry assigns an available slot; exit records duration and fee.
- Image/video vehicle detection with OpenCV and YOLOv8, with a classical OpenCV fallback when Ultralytics is unavailable.
- Random Forest occupancy classification trained only from completed MongoDB parking sessions. It does not generate synthetic training records. Per-zone free-slot estimates are based on observed session overlap.
- Analytics dashboards and nine PyMongo aggregation pipelines.
- Database Explorer for collections, validation schemas, indexes, CRUD examples, pipelines, and query results.
- In-app documentation and 42 beginner-friendly viva questions.

## Requirements

- Windows 10/11
- Python 3.10, 3.11, or 3.12
- MongoDB Community Server 7.0 or a compatible MongoDB deployment
- Internet access for initial Python package installation and the first YOLOv8 model download

## Windows Setup

Open PowerShell or Command Prompt in the project directory:

```bat
cd /d path\to\nosql2
python -m venv .venv
.venv\Scripts\activate
copy .env.example .env
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Start MongoDB. If installed as a Windows service, run an elevated terminal and use:

```bat
net start MongoDB
```

Alternatively, start the MongoDB server executable with a data directory configured for your installation. Then seed the database and launch Flask:

```bat
python database\seed_data.py
python app.py
```

Open <http://localhost:5000>. `run.bat` can also install dependencies, seed data, and start the application.

The first run creates the six collections, applies JSON Schema validators and indexes, and seeds data if the database has no vehicle records. The seed script is safe to re-run for collections that already contain its minimum sample counts; it does not clear existing documents.

## Configuration

Edit `.env` for local settings:

| Variable | Default | Purpose |
| --- | --- | --- |
| `MONGO_URI` | `mongodb://localhost:27017/` | MongoDB connection string |
| `MONGO_DB_NAME` | `smart_parking_db` | Database name |
| `FLASK_SECRET_KEY` | development value | Flask session/signing key; replace for deployment |
| `FLASK_DEBUG` | `True` | Flask debug mode; disable outside local development |
| `FLASK_PORT` | `5000` | HTTP port |
| `UPLOAD_FOLDER` | `static/uploads` | Uploaded and annotated vision files |
| `MAX_CONTENT_LENGTH` | `52428800` | Upload limit in bytes (50 MB) |

Never commit production credentials or a production secret key.

## Database Design

| Collection | Purpose |
| --- | --- |
| `vehicles` | Vehicle registrations and owner contact details |
| `parking_zones` | Floors, slot capacities, zone types, and hourly rates |
| `parking_slots` | Individual slots and their availability status |
| `parking_sessions` | Vehicle, slot, entry/exit, duration, fee, and payment state |
| `detection_logs` | Computer-vision results and annotated image paths |
| `prediction_history` | Model forecast, confidence, zone, and optional later actual count |

MongoDB JSON Schema validation is configured in `database/collections.py`; indexes are configured in `database/indexes.py`. PyMongo aggregation pipelines are defined in `database/aggregations.py` and exposed through the Explorer and analytics routes.

## Machine Learning Notes

Use the ML Prediction page to train the classifier after there are enough completed sessions with both occupied and free observations. Training uses the entry and exit times in `parking_sessions`; prediction inputs are hour, weekday, month, and zone. The model predicts an occupied/free class, and the displayed free-slot estimate is derived from the matching zone's historical observations. Insufficient history returns an explanatory error instead of training on generated data. Model files are stored under `ml/models/` and are ignored by version control if configured locally.

## Computer Vision Notes

Upload supported images or videos from the Vision page. The first YOLOv8 run may download `yolov8n.pt`; allow time and disk space for that download. Detection is an estimate, not a replacement for a calibrated camera/slot-occupancy system. Only test with media you are allowed to process.

## Project Layout

```text
app.py                  Flask application and startup initialization
config.py               Environment settings and MongoDB connection
 database/               Schemas, indexes, seed data, and aggregations
 routes/                 Flask blueprints and JSON APIs
 ml/                     Feature extraction and Random Forest model
 vision/                 YOLO/OpenCV detection
 templates/              Bootstrap/Jinja pages
 static/                 Stylesheets and uploaded/annotated media
```

## Troubleshooting

- **MongoDB connection warning:** Confirm the MongoDB service is running and `MONGO_URI` is correct.
- **No ML model/training rejected:** Add completed entry/exit sessions for the zones; both occupied and free observations are required.
- **YOLO model unavailable:** Check network access for the first model download. The detector attempts an OpenCV fallback when Ultralytics is not installed.
- **Port already in use:** Set another `FLASK_PORT` in `.env`.
- **Windows package installation fails:** Use Python 3.10-3.12 and recreate the virtual environment before installing the pinned requirements.

## Project Report

See [PROJECT_REPORT.md](PROJECT_REPORT.md) for the architecture, data design, workflows, and evaluation notes. In-app documentation is available at `/docs` after launching the app.
