import logging
from apscheduler.schedulers.background import BackgroundScheduler
from services.iot_service import get_sensor_data
from services.db_service import insert_weather_conditions

logger = logging.getLogger(__name__)

def sync_flood_data():
    try:
        data = get_sensor_data()
        logger.debug(f"Fetched sensor data: {data}")
        if data:
            river_level = data.get("water_level")
            soil_moisture = data.get("soil_moisture")
            humidity = data.get("humidity")
            temperature = data.get("temperature")

            # Insert into weather_conditions (date/time are set in the DB function if not provided)
            insert_weather_conditions(
                river_level=river_level,
                soil_moisture=soil_moisture,
                humidity=humidity,
                temperature=temperature,
            )
            logger.info("Inserted weather conditions into DB")
        else:
            logger.warning("No sensor data available.")
    except Exception as e:
        logger.exception("Error during sync_flood_data")

def start_scheduler():
    try:
        scheduler = BackgroundScheduler()
        scheduler.add_job(sync_flood_data, "interval", minutes=5)
        scheduler.start()
        logger.info("Background scheduler started")
    except Exception:
        logger.exception("Failed to start scheduler")
