import logging
import sys
import time
from flask import Flask
from routes.api import api
from tasks.scheduler import start_scheduler
from flask_cors import CORS
from services.mqtt_service import check_mqtt_connection, _ensure_client
from services.db_service import check_db_connection

# Configure logging early
logging.basicConfig(level=logging.DEBUG, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")
logger = logging.getLogger(__name__)

def validate_connections(max_retries=5, retry_delay=3):
    """
    Validate MQTT and SQL database connections before starting the app.
    Retries if connections fail initially.
    
    Args:
        max_retries: Maximum number of retry attempts
        retry_delay: Seconds to wait between retries
    
    Returns:
        bool: True if both connections are successful, False otherwise
    """
    logger.info("=" * 60)
    logger.info("STARTING CONNECTION VALIDATION")
    logger.info("=" * 60)
    
    for attempt in range(1, max_retries + 1):
        logger.info(f"Connection check attempt {attempt}/{max_retries}")
        
        # Check MQTT connection
        logger.info("Checking MQTT connection...")
        try:
            _ensure_client()  # Ensure client is initialized
            time.sleep(2)  # Give client time to connect
            mqtt_ok, mqtt_msg = check_mqtt_connection()
            if mqtt_ok:
                logger.info(f"✓ MQTT: {mqtt_msg}")
            else:
                logger.error(f"✗ MQTT: {mqtt_msg}")
        except Exception as e:
            mqtt_ok = False
            mqtt_msg = str(e)
            logger.error(f"✗ MQTT Error: {mqtt_msg}")
        
        # Check Database connection and initialize tables
        logger.info("Checking SQL Database connection and initializing tables...")
        try:
            db_ok, db_msg = check_db_connection()
            if db_ok:
                logger.info(f"✓ Database: {db_msg}")
            else:
                logger.error(f"✗ Database: {db_msg}")
        except Exception as e:
            db_ok = False
            db_msg = str(e)
            logger.error(f"✗ Database Error: {db_msg}")
        
        # Check if both connections are successful
        if mqtt_ok and db_ok:
            logger.info("=" * 60)
            logger.info("✓ ALL CONNECTIONS SUCCESSFUL")
            logger.info("✓ DATABASE TABLES INITIALIZED")
            logger.info("=" * 60)
            return True
        
        # Retry logic
        if attempt < max_retries:
            logger.warning(f"Connection validation failed. Retrying in {retry_delay} seconds...")
            time.sleep(retry_delay)
        else:
            logger.error("=" * 60)
            logger.error("✗ CONNECTION VALIDATION FAILED")
            logger.error(f"MQTT Status: {'OK' if mqtt_ok else 'FAILED'} - {mqtt_msg}")
            logger.error(f"Database Status: {'OK' if db_ok else 'FAILED'} - {db_msg}")
            logger.error("=" * 60)
            return False
    
    return False

app = Flask(__name__)
# Allow any localhost port during development
CORS(app, resources={r"/api/*": {"origins": "*"}})  # Option 1: Allow all (use only in development)
# OR use this for localhost-only access from any port:
# CORS(app, resources={r"/api/*": {"origins": ["http://localhost:*", "http://127.0.0.1:*"]}})
# OR specify multiple ports:
# CORS(app, resources={r"/api/*": {"origins": ["http://localhost:2574", "http://localhost:3000", "http://localhost:8080"]}})
app.register_blueprint(api)

# Validate connections before starting
if not validate_connections():
    logger.critical("Failed to establish required connections. Exiting...")
    sys.exit(1)

# Start background scheduler only after successful connection validation
start_scheduler()

@app.route("/")
def home():
    return "Flood Monitoring Backend Running 🚀"

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
