from flask import Blueprint, jsonify, request
from services.db_service import check_db_connection, get_historical_sensor_data
from services.mqtt_service import check_mqtt_connection
from services.iot_service import get_sensor_data, check_firebase_connection
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

api = Blueprint("api", __name__)

# Historical + filtered data (used by frontend's fetchHistoricalData)
@api.route("/api/data", methods=["GET"])
def get_all_data():
    start_date = request.args.get("startDate")
    end_date = request.args.get("endDate")

    # Example: load from database
    data = get_historical_sensor_data(start_date, end_date)

    # Expected JSON structure for frontend
    return jsonify({
        "temperature": [
            {"timestamp": item["timestamp"], "value": item["temperature"]}
            for item in data
        ],
        "humidity": [
            {"timestamp": item["timestamp"], "value": item["humidity"]}
            for item in data
        ],
        "soil_moisture": [
            {"timestamp": item["timestamp"], "value": item["soil_moisture"]}
            for item in data
        ],
        "water_level": [
            {"timestamp": item["timestamp"], "value": item["water_level"]}
            for item in data
        ],
    })

# Live/latest sensor data
@api.route("/api/data/sensors", methods=["GET"])
def data_sensors():
    latest = get_sensor_data()
    return jsonify({
        "temperature": {"value": latest.get("temperature")},
        "humidity": {"value": latest.get("humidity")},
        "soil_moisture": {"value": latest.get("soil_moisture")},
        "water_level": {"value": latest.get("water_level")},
    })

# Health check endpoint
@api.route("/api/health", methods=["GET"])
def health():
    mqtt_ok, mqtt_msg = check_mqtt_connection()
    db_ok, db_msg = check_db_connection()
    status = "ok" if mqtt_ok and db_ok else "degraded"
    return jsonify({
        "status": status,
        "mqtt": {"ok": mqtt_ok, "error": None if mqtt_ok else mqtt_msg},
        "database": {"ok": db_ok, "error": None if db_ok else db_msg},
    })

@api.route("/debug/mqtt-status", methods=["GET"])
def debug_mqtt_status():
    """Debug endpoint to check MQTT connection status."""
    try:
        is_connected, message = check_firebase_connection()
        return jsonify({
            "status": "connected" if is_connected else "disconnected",
            "message": message,
            "timestamp": datetime.utcnow().isoformat()
        }), 200 if is_connected else 503
    except Exception as e:
        logger.exception("Error checking MQTT status")
        return jsonify({"error": str(e)}), 500

@api.route("/debug/db-status", methods=["GET"])
def debug_db_status():
    """Debug endpoint to check SQL database connection status."""
    try:
        is_connected, message = check_db_connection()
        return jsonify({
            "status": "connected" if is_connected else "disconnected",
            "message": message,
            "timestamp": datetime.utcnow().isoformat()
        }), 200 if is_connected else 503
    except Exception as e:
        logger.exception("Error checking database status")
        return jsonify({"error": str(e)}), 500

@api.route("/debug/system-status", methods=["GET"])
def debug_system_status():
    """Combined debug endpoint for all system connections."""
    try:
        mqtt_ok, mqtt_msg = check_firebase_connection()
        db_ok, db_msg = check_db_connection()
        
        return jsonify({
            "mqtt": {
                "status": "connected" if mqtt_ok else "disconnected",
                "message": mqtt_msg
            },
            "database": {
                "status": "connected" if db_ok else "disconnected",
                "message": db_msg
            },
            "overall_status": "healthy" if (mqtt_ok and db_ok) else "degraded",
            "timestamp": datetime.utcnow().isoformat()
        }), 200 if (mqtt_ok and db_ok) else 503
    except Exception as e:
        logger.exception("Error checking system status")
        return jsonify({"error": str(e)}), 500
