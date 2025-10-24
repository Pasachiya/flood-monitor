import logging
import uuid
from urllib.parse import urlparse
from typing import Dict, Optional, Any

import paho.mqtt.client as mqtt

from config import (
    MQTT_BROKER_URL,
    MQTT_CLIENT_ID,
    MQTT_USERNAME,
    MQTT_PASSWORD,
    MQTT_TOPIC_TEMPERATURE,
    MQTT_TOPIC_HUMIDITY,
    MQTT_TOPIC_QUOTE,
    MQTT_TOPIC_EMAIL,
    MQTT_TOPIC_PRIORITY,
    MQTT_TOPIC_SOIL_MOISTURE,
    MQTT_TOPIC_WATER_LEVEL,
)

logger = logging.getLogger(__name__)

_latest_messages: Dict[str, Any] = {}
_client: Optional[mqtt.Client] = None

def _parse_broker(url: str):
    parsed = urlparse(url)
    if not parsed.hostname or not parsed.port:
        raise ValueError(f"Invalid MQTT_BROKER_URL: {url}")
    return parsed.scheme, parsed.hostname, parsed.port

def _on_connect(client: mqtt.Client, userdata, flags, rc):
    if rc == 0:
        logger.info("MQTT connected")
        topics = [
            t for t in [
                MQTT_TOPIC_TEMPERATURE,
                MQTT_TOPIC_HUMIDITY,
                MQTT_TOPIC_QUOTE,
                MQTT_TOPIC_EMAIL,
                MQTT_TOPIC_PRIORITY,
                MQTT_TOPIC_SOIL_MOISTURE,
                MQTT_TOPIC_WATER_LEVEL,
            ] if t
        ]
        for t in topics:
            try:
                client.subscribe(t, qos=1)
                logger.debug(f"Subscribed to {t}")
            except Exception:
                logger.exception(f"Failed subscribing to {t}")
    else:
        logger.error(f"MQTT connection failed rc={rc}")

def _on_disconnect(client: mqtt.Client, userdata, rc):
    if rc != 0:
        logger.warning(f"Unexpected MQTT disconnect rc={rc}, attempting reconnect...")
    # paho will auto-retry if reconnect_delay_set was used

def _on_message(client: mqtt.Client, userdata, msg: mqtt.MQTTMessage):
    try:
        payload: Any
        try:
            payload = msg.payload.decode("utf-8")
        except Exception:
            payload = msg.payload  # raw bytes fallback
        _latest_messages[msg.topic] = payload
        logger.debug(f"MQTT message on {msg.topic}: {str(payload)[:120]}")
    except Exception:
        logger.exception("Error handling MQTT message")

def _ensure_client():
    global _client
    if _client is not None:
        return

    if not MQTT_BROKER_URL:
        raise RuntimeError("MQTT_BROKER_URL is not configured")

    scheme, host, port = _parse_broker(MQTT_BROKER_URL)
    use_tls = scheme == "mqtts"

    # Generate unique client ID per run
    unique_client_id = f"{MQTT_CLIENT_ID}-{uuid.uuid4().hex[:8]}"
    client = mqtt.Client(client_id=unique_client_id, clean_session=True, protocol=mqtt.MQTTv311)
    client.enable_logger(logger)

    if MQTT_USERNAME:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD or None)

    if use_tls:
        # Use system CA store; adjust if your broker uses custom CA
        client.tls_set()
        client.tls_insecure_set(False)

    client.on_connect = _on_connect
    client.on_disconnect = _on_disconnect
    client.on_message = _on_message

    # Backoff for reconnects
    client.reconnect_delay_set(min_delay=1, max_delay=30)

    logger.info(f"Connecting to MQTT broker {host}:{port} (tls={use_tls}) as {unique_client_id}")
    
    try:
        client.connect(host, port=port, keepalive=60)
        client.loop_start()
        _client = client
        logger.info("MQTT client loop started")
    except Exception as e:
        logger.error(f"Failed to connect to MQTT broker: {e}")
        raise

# Initialize on import to match previous "eager init" behavior
try:
    _ensure_client()
except Exception:
    logger.exception("Failed to initialize MQTT client at import time")

def publish(topic: str, payload: Any, qos: int = 1, retain: bool = False):
    _ensure_client()
    if not topic:
        raise ValueError("topic is required")
    result = _client.publish(topic, payload=payload, qos=qos, retain=retain)
    return result.rc

def get_latest(topic: Optional[str] = None) -> Any:
    if topic is None:
        return dict(_latest_messages)
    return _latest_messages.get(topic)

def check_mqtt_connection():
    """
    Check if the MQTT client is connected.
    Returns: (is_connected: bool, message: str)
    """
    try:
        if _client is None:
            logger.warning("MQTT client check: Client not initialized")
            return False, "MQTT client not initialized"
        
        if _client.is_connected():
            logger.debug(f"MQTT client check: Connected to {MQTT_BROKER_URL}")
            return True, f"MQTT client connected to {MQTT_BROKER_URL}"
        else:
            logger.warning("MQTT client check: Client exists but not connected")
            return False, "MQTT client disconnected"
    except Exception as e:
        logger.exception("Error checking MQTT connection status")
        return False, f"Error checking MQTT status: {str(e)}"

def stop_mqtt():
    global _client
    if _client:
        try:
            _client.loop_stop()
            _client.disconnect()
        finally:
            _client = None