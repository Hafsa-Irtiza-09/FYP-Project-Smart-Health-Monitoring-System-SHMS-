import sqlite3
from datetime import datetime

DATABASE_NAME = 'health_data.db'

def get_db_connection():
    """Create and return a database connection"""
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row 
    return conn

def init_db():
    """Initialize the database with the health_records table"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS health_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date DATE NOT NULL,
            weight REAL NOT NULL,
            blood_pressure_systolic INTEGER NOT NULL,
            blood_pressure_diastolic INTEGER NOT NULL,
            blood_sugar REAL NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()
    print("Database initialized successfully!")

def add_health_record(date, weight, bp_systolic, bp_diastolic, blood_sugar):
    """Add a new health record to the database"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO health_records (date, weight, blood_pressure_systolic, 
                                   blood_pressure_diastolic, blood_sugar)
        VALUES (?, ?, ?, ?, ?)
    ''', (date, weight, bp_systolic, bp_diastolic, blood_sugar))
    
    conn.commit()
    conn.close()

def get_all_records():
    """Retrieve all health records ordered by date descending"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT id, date, weight, blood_pressure_systolic, 
               blood_pressure_diastolic, blood_sugar, created_at
        FROM health_records
        ORDER BY date DESC
    ''')
    
    records = cursor.fetchall()
    conn.close()
    return records

def get_records_for_charts():
    """Retrieve records ordered by date ascending for chart visualization"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT date, weight, blood_pressure_systolic, 
               blood_pressure_diastolic, blood_sugar
        FROM health_records
        ORDER BY date ASC
    ''')
    
    records = cursor.fetchall()
    conn.close()
    return records

def delete_health_record(record_id):
    """Delete a health record by ID"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM health_records WHERE id = ?', (record_id,))
    
    conn.commit()
    conn.close()

def delete_all_health_record():
    """Delete a all health records"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM health_records')
    
    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
