import os
from dotenv import load_dotenv

# Load environment variables from .env at project root
load_dotenv()

# Azure SQL Database connection string
AZURE_SQL_CONNECTION_STRING = (
    "Driver={ODBC Driver 18 for SQL Server};"
    "Server=tcp:iotdatafromdevice.database.windows.net,1433;"
    "Database=iotdata;"
    "Uid=sadeepa;"
    "Pwd=Qwerty1234;"
    "Encrypt=yes;"
    "TrustServerCertificate=no;"
    "Connection Timeout=30;"
)

# MQTT configuration
MQTT_BROKER_URL = os.getenv("MQTT_BROKER_URL")  # e.g., mqtts://host:8883
MQTT_CLIENT_ID = os.getenv("MQTT_CLIENT_ID", "auralink-backend")
MQTT_USERNAME = os.getenv("MQTT_USERNAME")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")

# Topics (subscribe/publish as needed)
MQTT_TOPIC_TEMPERATURE = os.getenv("MQTT_TOPIC_TEMPERATURE")
MQTT_TOPIC_HUMIDITY = os.getenv("MQTT_TOPIC_HUMIDITY")
MQTT_TOPIC_QUOTE = os.getenv("MQTT_TOPIC_QUOTE")
MQTT_TOPIC_EMAIL = os.getenv("MQTT_TOPIC_EMAIL")
MQTT_TOPIC_PRIORITY = os.getenv("MQTT_TOPIC_PRIORITY")
# New: soil moisture topic
MQTT_TOPIC_SOIL_MOISTURE = os.getenv("MQTT_TOPIC_SOIL_MOISTURE")
# New: water level topic
MQTT_TOPIC_WATER_LEVEL = os.getenv("MQTT_TOPIC_WATER_LEVEL")

# Validation: Log warnings for missing critical configuration
if not MQTT_BROKER_URL:
    import logging
    logging.warning("MQTT_BROKER_URL is not set in environment variables")
if not MQTT_USERNAME:
    import logging
    logging.warning("MQTT_USERNAME is not set in environment variables")
