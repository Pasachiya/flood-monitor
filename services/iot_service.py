import logging
from services.mqtt_service import get_latest as _mqtt_get_latest, check_mqtt_connection as _mqtt_check
from config import MQTT_TOPIC_TEMPERATURE, MQTT_TOPIC_HUMIDITY, MQTT_TOPIC_SOIL_MOISTURE, MQTT_TOPIC_WATER_LEVEL

logger = logging.getLogger(__name__)

logger.info("Using MQTT (iot_service) for IoT data")

def get_flood_data():
    """Return latest sensor messages keyed by topic (via MQTT)."""
    return _mqtt_get_latest()  # returns dict[topic] = last payload

def check_firebase_connection():
    """Return (ok: bool, message: str) indicating MQTT connectivity."""
    return _mqtt_check()

# New: normalized sensor snapshot for API
def get_sensor_data():
    latest = _mqtt_get_latest()
    def _num(v):
        try:
            return float(v)
        except Exception:
            return v
    return {
        "temperature": _num(latest.get(MQTT_TOPIC_TEMPERATURE)),
        "humidity": _num(latest.get(MQTT_TOPIC_HUMIDITY)),
        "soil_moisture": _num(latest.get(MQTT_TOPIC_SOIL_MOISTURE)),
        "water_level": _num(latest.get(MQTT_TOPIC_WATER_LEVEL)),
    }