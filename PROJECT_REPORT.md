# Project Report

## Intelligent Smart Parking Management and Availability Prediction System

**Course:** LPU CSE494 - Intelligent NoSQL Databases  
**Application stack:** Python, Flask, MongoDB, PyMongo, HTML, CSS, JavaScript, Bootstrap, OpenCV, YOLOv8, and scikit-learn

## Abstract

This project provides a web application for managing parking zones, individual parking slots, registered vehicles, and parking sessions. Flask serves the dashboard and JSON APIs, while MongoDB stores operational records as BSON documents. The application adds computer-vision vehicle detection, data aggregation for operational analytics, and a Random Forest classifier that learns free/occupied patterns from completed parking sessions.

## Objectives

- Demonstrate document-oriented data design, MongoDB validation, indexing, and aggregation.
- Provide CRUD workflows for zones, slots, vehicles, and sessions.
- Record vehicle entry and exit, maintain slot state, and calculate fees from zone rates.
- Estimate vehicle counts from uploaded parking media.
- Train a classifier using historical MongoDB records and retain prediction history.
- Present current operations and analytics through a responsive web interface.

## Architecture

The Flask application in `app.py` registers feature blueprints from `routes/`. Each route reads or writes MongoDB through the shared PyMongo client in `config.py`. Database setup is split into collection validators (`database/collections.py`), indexes (`database/indexes.py`), sample data (`database/seed_data.py`), and reusable aggregation pipelines (`database/aggregations.py`). Jinja templates render the pages; JavaScript fetches JSON endpoints and updates tables and charts.

The vision module uses OpenCV to load and annotate media. When Ultralytics is installed, it lazily loads the YOLOv8 nano model and filters detections to vehicle classes. A classical OpenCV fallback is used if YOLO is unavailable. The ML module extracts occupancy examples from completed session entry/exit timestamps, trains a scikit-learn Random Forest Classifier, saves it with joblib, and writes prediction records to MongoDB.

## MongoDB Data Design

The database contains six collections:

- `vehicles`: unique license plate, vehicle type, owner/contact data, and creation time.
- `parking_zones`: zone name, floor, capacity, hourly rate, category, and creation time.
- `parking_slots`: unique slot label, zone ObjectId, status, floor, and optional preferred vehicle type.
- `parking_sessions`: vehicle/slot/zone ObjectIds, entry and exit timestamps, duration, fee, payment status, and active/completed status.
- `detection_logs`: source filename/type, detection count, confidence, output path, and detection details.
- `prediction_history`: prediction timestamp, zone, hour/day, estimated free slots, confidence, and optional actual count.

MongoDB JSON Schema validators enforce required fields, BSON types, enumerated values, numeric limits, and contact formatting. Indexes support unique identifiers, filtering by zone/status, session lookups, text search, and timestamp access. Detection logs use a TTL index to expire records after 30 days.

## Main Workflows

### Parking Operations

Administrators create and update zones, slots, and vehicle records through the management pages. Vehicle entry validates the registration, locates an available slot (optionally in a selected zone), creates an active session, and marks that slot occupied. Vehicle exit computes elapsed time with a 15-minute minimum, applies the zone's hourly rate, completes the session, records payment state, and releases the slot.

### Computer Vision

The user uploads parking imagery or video. OpenCV reads the media and YOLOv8 identifies supported vehicle classes, returning bounding boxes and confidence values. Annotated results and detection details are saved for review. The detector's count estimates vehicles visible in the media; it does not by itself map each vehicle to a marked parking-space polygon.

### Availability Prediction

Training uses completed MongoDB sessions. For each distinct entry or exit timestamp, the feature extractor counts overlapping sessions in that zone and labels the observation free or occupied. Features include hour, weekday, weekend indicator, month, and zone index. The Random Forest is trained only when there are enough real observations from both classes; no random synthetic fallback is used. The UI shows the predicted class, probability, and an estimated free-slot count based on the training observations for that zone and class.

### Analytics and Aggregation

The application includes nine PyMongo pipelines for occupancy by zone, daily/monthly revenue, peak hours, vehicle mix, average session duration, frequent vehicles, idle slots, and zone efficiency. These pipelines run against live MongoDB collections and are available through the analytics pages and Database Explorer.

## Running the Application

1. Install Python 3.10, 3.11, or 3.12 and MongoDB Community Server.
2. Create and activate a virtual environment, copy `.env.example` to `.env`, and install `requirements.txt`.
3. Start MongoDB, then run `python database/seed_data.py`.
4. Start the server with `python app.py` and open `http://localhost:5000`.

The README contains the full Windows commands and configuration reference.

## Verification and Limitations

The application was tested in an isolated Python 3.12 environment against a disposable local MongoDB database. Verification covered collection creation, schema validators and indexes, all six seed datasets, session-to-slot references, the prediction API, all nine aggregation pipelines, CRUD, vehicle entry/exit and fee calculation, analytics, Database Explorer, all page routes, and an image upload through the OpenCV fallback. The recruiter-sized demo now retains 75 documents across the six collections; its model retrains from 38 session-boundary observations and scored 0% on its small held-out split. This score is not a useful estimate of production performance; it demonstrates why representative historical data is necessary. A clean compact seed was also verified to train from 40 real observations. Full YOLO inference was not exercised because Ultralytics and its model weights were not installed in the verification environment.

Prediction quality depends on representative completed sessions across multiple times and zones. The supplied seed data is demonstration data and should not be treated as a measured campus traffic dataset. The occupancy labels are inferred from overlapping session records and assume a session represents one occupied space. Vision counts depend on camera angle, lighting, occlusion, image quality, and model performance. Production deployment should add authentication, HTTPS, upload scanning, backups, and monitoring; the current Flask debug default is intended for local development only.

## Conclusion

The project demonstrates a MongoDB-centered parking workflow from schema validation and CRUD through aggregation, computer vision, and historical ML prediction. Its modular structure makes it suitable for a CA2 demonstration and provides clear boundaries for future improvements such as transaction-safe entry/exit, calibrated camera regions, and richer occupancy history.
