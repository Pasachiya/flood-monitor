import pyodbc
from config import AZURE_SQL_CONNECTION_STRING
from services.db_service import initialize_tables

# Removed legacy FloodData DDL
# CREATE_TABLE_SQL = """ ... """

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

def init_db():
    """Initialize database tables. This script is now optional since app.py handles initialization."""
    success, message = initialize_tables()
    if success:
        print(f"✓ {message}")
    else:
        print(f"✗ {message}")
    return success

if __name__ == "__main__":
    import sys
    if init_db():
        sys.exit(0)
    else:
        sys.exit(1)