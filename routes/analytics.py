"""
routes/analytics.py – Chart Data & Analytics Endpoints
"""
from flask import Blueprint, jsonify, render_template
from config import get_db
from database.aggregations import (
    daily_revenue_last_30_days,
    peak_hours_analysis,
    vehicle_type_distribution,
    avg_session_duration_per_zone,
    monthly_revenue_comparison,
    occupancy_rate_per_zone
)

bp = Blueprint("analytics", __name__)


@bp.route("/analytics")
def analytics_page():
    return render_template("analytics.html")


@bp.route("/api/analytics/daily-revenue")
def api_daily_revenue():
    db   = get_db()
    data = daily_revenue_last_30_days(db)
    return jsonify({
        "labels":  [d["date"] for d in data],
        "revenue": [d["total_revenue"] for d in data],
        "sessions":[d["session_count"] for d in data]
    })


@bp.route("/api/analytics/peak-hours")
def api_peak_hours():
    db   = get_db()
    data = peak_hours_analysis(db)
    hours = list(range(24))
    # Map results to full 24-hour array
    hour_map = {d["hour"]: d for d in data}
    return jsonify({
        "labels":   [f"{h:02d}:00" for h in hours],
        "sessions": [hour_map.get(h, {}).get("session_count", 0) for h in hours],
        "revenue":  [hour_map.get(h, {}).get("total_revenue", 0) for h in hours]
    })


@bp.route("/api/analytics/vehicle-types")
def api_vehicle_types():
    db   = get_db()
    data = vehicle_type_distribution(db)
    return jsonify({
        "labels":     [d["vehicle_type"] for d in data],
        "counts":     [d["count"] for d in data],
        "percentages":[d["percentage"] for d in data]
    })


@bp.route("/api/analytics/zone-duration")
def api_zone_duration():
    db   = get_db()
    data = avg_session_duration_per_zone(db)
    return jsonify({
        "labels":   [d["zone_name"] for d in data],
        "duration": [d["avg_duration"] for d in data],
        "revenue":  [d["total_revenue"] for d in data],
        "sessions": [d["session_count"] for d in data]
    })


@bp.route("/api/analytics/monthly-revenue")
def api_monthly_revenue():
    db   = get_db()
    data = monthly_revenue_comparison(db)
    return jsonify({
        "labels":          [d["month"] for d in data],
        "revenue":         [d["total_revenue"] for d in data],
        "sessions":        [d["session_count"] for d in data],
        "unique_vehicles": [d["unique_vehicles"] for d in data]
    })


@bp.route("/api/analytics/occupancy-per-zone")
def api_occupancy_per_zone():
    db   = get_db()
    data = occupancy_rate_per_zone(db)
    return jsonify({
        "labels":        [d["zone_name"] for d in data],
        "occupancy_pct": [d["occupancy_pct"] for d in data],
        "available":     [d["available_slots"] for d in data],
        "occupied":      [d["occupied_slots"] for d in data],
        "reserved":      [d["reserved_slots"] for d in data],
        "total":         [d["total_slots"] for d in data]
    })


@bp.route("/api/analytics/summary")
def api_summary():
    db = get_db()
    # Quick KPIs for analytics page cards
    from database.aggregations import top_frequent_vehicles, zone_efficiency_score
    top_vehicles = top_frequent_vehicles(db)
    zones_eff    = zone_efficiency_score(db)

    return jsonify({
        "top_vehicles": top_vehicles[:5],
        "zone_efficiency": [{
            "zone_name":        z.get("zone_name"),
            "efficiency_score": z.get("efficiency_score"),
            "occupancy_rate":   z.get("occupancy_rate"),
            "total_revenue":    z.get("total_revenue"),
            "total_sessions":   z.get("total_sessions")
        } for z in zones_eff]
    })
