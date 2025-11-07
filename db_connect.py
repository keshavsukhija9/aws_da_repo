import os
import pymysql
from pymysql.err import OperationalError
import logging

logger = logging.getLogger(__name__)

def get_db_connection():
    """Get database connection"""
    try:
        # Try to connect to the specified database
        return pymysql.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            user=os.getenv('DB_USER', 'root'),
            password=os.getenv('DB_PASSWORD', ''),
            database=os.getenv('DB_NAME', 'medicine_detector'),
            port=int(os.getenv('DB_PORT', 3306)),
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False
        )
    except OperationalError as e:
        if "Unknown database" in str(e):
            # Try to connect without database to create it
            try:
                conn = pymysql.connect(
                    host=os.getenv('DB_HOST', 'localhost'),
                    user=os.getenv('DB_USER', 'root'),
                    password=os.getenv('DB_PASSWORD', ''),
                    port=int(os.getenv('DB_PORT', 3306)),
                    cursorclass=pymysql.cursors.DictCursor,
                    autocommit=False
                )
                with conn.cursor() as cursor:
                    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {os.getenv('DB_NAME', 'medicine_detector')}")
                conn.commit()
                conn.close()
                # Now try connecting to the created database
                return pymysql.connect(
                    host=os.getenv('DB_HOST', 'localhost'),
                    user=os.getenv('DB_USER', 'root'),
                    password=os.getenv('DB_PASSWORD', ''),
                    database=os.getenv('DB_NAME', 'medicine_detector'),
                    port=int(os.getenv('DB_PORT', 3306)),
                    cursorclass=pymysql.cursors.DictCursor,
                    autocommit=False
                )
            except OperationalError as e2:
                logger.error(f"Database creation/connection failed: {e2}")
                return None
        else:
            logger.error(f"Database connection failed: {e}")
            return None

def run_migrations():
    """Run database migrations"""
    conn = get_db_connection()
    if not conn:
        logger.error("Cannot run migrations: No database connection")
        return

    try:
        with conn.cursor() as cursor:
            # Create users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(80) UNIQUE NOT NULL,
                    email VARCHAR(120) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    role ENUM('customer', 'manufacturer') NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create medicine_batches table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS medicine_batches (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    batch_number VARCHAR(100) UNIQUE NOT NULL,
                    manufacturer_id INT NOT NULL,
                    medicine_name VARCHAR(255) NOT NULL,
                    manufacturing_date DATE NOT NULL,
                    expiry_date DATE NOT NULL,
                    qr_code_data TEXT,
                    qr_code_image_url VARCHAR(500),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (manufacturer_id) REFERENCES users(id)
                )
            """)

            # Create medicine_scans table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS medicine_scans (
                    id VARCHAR(36) PRIMARY KEY,
                    image_filename VARCHAR(255),
                    s3_image_url VARCHAR(500),
                    scan_result ENUM('real', 'fake') NOT NULL,
                    confidence_score DECIMAL(3,2) NOT NULL,
                    ai_model_version VARCHAR(20),
                    scan_metadata JSON,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    processing_time_seconds DECIMAL(5,2)
                )
            """)

        conn.commit()
        logger.info("Database migrations completed successfully")

    except Exception as e:
        conn.rollback()
        logger.error(f"Migration failed: {e}")
        raise
    finally:
        conn.close()