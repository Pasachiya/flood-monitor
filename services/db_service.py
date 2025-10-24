import logging
import pyodbc
import json
from config import AZURE_SQL_CONNECTION_STRING
from datetime import datetime

logger = logging.getLogger(__name__)

def get_connection():
    return pyodbc.connect(AZURE_SQL_CONNECTION_STRING)

def initialize_tables():
    """
    Create database tables if they don't exist.
    Returns: (success: bool, message: str)
    """
    CREATE_WEATHER_TABLE_SQL = """
    IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'weather_conditions')
    BEGIN
        CREATE TABLE weather_conditions (
            conditions_id INT IDENTITY(1,1) PRIMARY KEY,
            date DATE,
            time TIME,
            rainfall FLOAT NULL,
            area NVARCHAR(100) NULL,
            river_level FLOAT,
            soil_moisture FLOAT,
            elevation FLOAT NULL,
            humidity FLOAT,
            temperature FLOAT
        );
    END
    """
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        logger.info("Initializing database tables...")
        cursor.execute(CREATE_WEATHER_TABLE_SQL)
        conn.commit()
        
        # Verify table exists
        cursor.execute("""
            SELECT COUNT(*) 
            FROM INFORMATION_SCHEMA.TABLES 
            WHERE TABLE_NAME = 'weather_conditions'
        """)
        table_exists = cursor.fetchone()[0] > 0
        
        cursor.close()
        conn.close()
        
        if table_exists:
            logger.info("✓ Table 'weather_conditions' is ready")
            return True, "Database tables initialized successfully"
        else:
            logger.error("✗ Table 'weather_conditions' was not created")
            return False, "Failed to create weather_conditions table"
            
    except pyodbc.Error as e:
        logger.error(f"Database table initialization failed: {e}")
        return False, f"Table initialization failed: {str(e)}"
    except Exception as e:
        logger.exception("Unexpected error during table initialization")
        return False, f"Unexpected error: {str(e)}"

def check_db_connection():
    """
    Check if the database connection is working and initialize tables.
    Returns: (is_connected: bool, message: str)
    """
    try:
        # First, test basic connection
        conn = pyodbc.connect(AZURE_SQL_CONNECTION_STRING)
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        cursor.close()
        conn.close()
        logger.info("Database connection check: SUCCESS")
        
        # Then, initialize tables
        tables_ok, tables_msg = initialize_tables()
        if not tables_ok:
            return False, f"Connection OK but {tables_msg}"
        
        return True, "Database connection is healthy and tables are ready"
        
    except pyodbc.Error as e:
        logger.error(f"Database connection check failed: {e}")
        return False, f"Database connection failed: {str(e)}"
    except Exception as e:
        logger.exception("Unexpected error checking database connection")
        return False, f"Unexpected error: {str(e)}"

def _extract_numeric_value(value):
    """
    Extract numeric value from various input formats.
    Handles: float, int, string, JSON string, dict with 'value' key
    Returns: float or None
    """
    if value is None:
        return None
    
    # If it's already a number
    if isinstance(value, (int, float)):
        return float(value)
    
    # If it's a string, try to parse as JSON first
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            if isinstance(parsed, dict):
                value = parsed  # Now treat it as a dict
            elif isinstance(parsed, (int, float)):
                return float(parsed)
        except (json.JSONDecodeError, ValueError):
            # Not JSON, try direct float conversion
            try:
                return float(value)
            except (ValueError, TypeError):
                logger.warning(f"Could not convert '{value}' to float")
                return None
    
    # If it's a dictionary (e.g., {"value": 27.8, "unit": "C"})
    if isinstance(value, dict):
        val = value.get('value')
        if val is not None:
            try:
                return float(val)
            except (ValueError, TypeError):
                logger.warning(f"Could not convert dict value '{val}' to float")
                return None
    
    logger.warning(f"Could not extract numeric value from: {value}")
    return None

def insert_weather_conditions(
    river_level,
    soil_moisture,
    humidity,
    temperature,
    date_str=None,
    time_str=None,
    rainfall=None,
    area=None,
    elevation=None,
):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        if date_str is None or time_str is None:
            now = datetime.now()
            date_obj = date_str if isinstance(date_str, datetime) else (datetime.strptime(date_str, "%Y-%m-%d").date() if date_str else now.date())
            time_obj = time_str if hasattr(time_str, 'hour') else (datetime.strptime(time_str, "%H:%M:%S").time() if time_str else now.time())
        else:
            # Convert string to date and time objects
            date_obj = datetime.strptime(date_str, "%Y-%m-%d").date() if isinstance(date_str, str) else date_str
            time_obj = datetime.strptime(time_str, "%H:%M:%S").time() if isinstance(time_str, str) else time_str

        # Extract and convert numeric values
        river_level_float = _extract_numeric_value(river_level)
        soil_moisture_float = _extract_numeric_value(soil_moisture)
        humidity_float = _extract_numeric_value(humidity)
        temperature_float = _extract_numeric_value(temperature)
        rainfall_float = _extract_numeric_value(rainfall)
        elevation_float = _extract_numeric_value(elevation)

        query = """
            INSERT INTO weather_conditions
                (date, time, rainfall, area, river_level, soil_moisture, elevation, humidity, temperature)
            VALUES
                (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        cursor.execute(
            query,
            (date_obj, time_obj, rainfall_float, area, river_level_float, soil_moisture_float, elevation_float, humidity_float, temperature_float),
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()

def fetch_all_data():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT date, time, river_level, soil_moisture, humidity, temperature, rainfall, area, elevation
        FROM weather_conditions
        ORDER BY date, time
    """)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

def get_historical_sensor_data(start_date=None, end_date=None, limit=100):
    """
    Fetch historical sensor data from weather_conditions table.
    
    Args:
        start_date: Optional start date filter (ISO format string)
        end_date: Optional end date filter (ISO format string)
        limit: Maximum number of records to return (default 100)
    
    Returns:
        List of dictionaries with timestamp, temperature, humidity, soil_moisture, water_level
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        query = """
            SELECT 
                CONVERT(VARCHAR, date, 23) + 'T' + time AS timestamp,
                river_level AS water_level,
                soil_moisture,
                humidity,
                temperature
            FROM weather_conditions
            WHERE 1=1
        """
        params = []
        
        if start_date:
            query += " AND date >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND date <= ?"
            params.append(end_date)
        
        query += " ORDER BY date DESC, time DESC"
        
        # Apply limit using TOP since pyodbc doesn't support LIMIT
        query = query.replace("SELECT ", f"SELECT TOP {limit} ")
        
        cursor.execute(query, params)
        
        # Convert rows to list of dictionaries
        columns = [column[0] for column in cursor.description]
        results = []
        for row in cursor.fetchall():
            results.append(dict(zip(columns, row)))
        
        return results
    except Exception as e:
        logger.exception("Error fetching historical sensor data")
        return []
    finally:
        cursor.close()
        conn.close()
