import sqlite3
import os

DB_FILE = os.path.join(os.path.dirname(__file__), "voyaai.db")

def get_connection():
    """Returns a connection to the SQLite database with row factory enabled."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database schema if it doesn't already exist."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. User Profile Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_profile (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        age INTEGER,
        country TEXT,
        travel_style TEXT
    )
    """)
    
    # 2. Trips Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS trips (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        starting_location TEXT NOT NULL,
        destination TEXT NOT NULL,
        budget REAL NOT NULL,
        number_of_days INTEGER NOT NULL,
        number_of_travelers INTEGER NOT NULL,
        travel_month TEXT NOT NULL,
        interests TEXT NOT NULL,
        travel_distance REAL,
        travel_time REAL,
        transport_mode TEXT,
        route_summary TEXT,
        total_spent REAL DEFAULT 0.0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # 3. Itineraries & Packing Checklist Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS itineraries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        trip_id INTEGER NOT NULL,
        itinerary_content TEXT NOT NULL,
        packing_checklist TEXT,
        final_recommendations TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (trip_id) REFERENCES trips (id) ON DELETE CASCADE
    )
    """)
    
    # Run column migration for older database versions
    try:
        cursor.execute("ALTER TABLE itineraries ADD COLUMN final_recommendations TEXT")
    except sqlite3.OperationalError:
        pass  # Column already exists
        
    try:
        cursor.execute("ALTER TABLE trips ADD COLUMN total_spent REAL DEFAULT 0.0")
    except sqlite3.OperationalError:
        pass  # Column already exists
    
    # 4. Expenses Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        trip_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        category TEXT NOT NULL,
        description TEXT,
        date TEXT NOT NULL,
        FOREIGN KEY (trip_id) REFERENCES trips (id) ON DELETE CASCADE
    )
    """)
    
    conn.commit()
    conn.close()

# User Profile CRUD
def save_user_profile(name, age, country, travel_style):
    """Saves the user profile (maintaining a single record with ID 1)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM user_profile LIMIT 1")
    row = cursor.fetchone()
    
    if row:
        cursor.execute("""
        UPDATE user_profile 
        SET name = ?, age = ?, country = ?, travel_style = ?
        WHERE id = ?
        """, (name, age, country, travel_style, row['id']))
    else:
        cursor.execute("""
        INSERT INTO user_profile (id, name, age, country, travel_style)
        VALUES (1, ?, ?, ?, ?)
        """, (name, age, country, travel_style))
        
    conn.commit()
    conn.close()

def get_user_profile():
    """Retrieves the single user profile record, or None."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM user_profile WHERE id = 1")
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

# Trips CRUD
def save_trip(starting_location, destination, budget, number_of_days, number_of_travelers, 
              travel_month, interests, travel_distance, travel_time, transport_mode, route_summary):
    """Saves a trip and returns its auto-generated ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO trips (
        starting_location, destination, budget, number_of_days, number_of_travelers, 
        travel_month, interests, travel_distance, travel_time, transport_mode, route_summary
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (starting_location, destination, budget, number_of_days, number_of_travelers,
          travel_month, interests, travel_distance, travel_time, transport_mode, route_summary))
    trip_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return trip_id

def get_trips():
    """Retrieves all saved trips, ordered by creation time descending."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM trips ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_trip(trip_id):
    """Retrieves a specific trip by its ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM trips WHERE id = ?", (trip_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

# Itineraries CRUD
def save_itinerary(trip_id, itinerary_content, packing_checklist, final_recommendations=""):
    """Saves the AI itinerary, packing checklist, and final recommendations for a trip."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if itinerary already exists for this trip
    cursor.execute("SELECT id FROM itineraries WHERE trip_id = ?", (trip_id,))
    row = cursor.fetchone()
    
    if row:
        cursor.execute("""
        UPDATE itineraries 
        SET itinerary_content = ?, packing_checklist = ?, final_recommendations = ?
        WHERE trip_id = ?
        """, (itinerary_content, packing_checklist, final_recommendations, trip_id))
    else:
        cursor.execute("""
        INSERT INTO itineraries (trip_id, itinerary_content, packing_checklist, final_recommendations)
        VALUES (?, ?, ?, ?)
        """, (trip_id, itinerary_content, packing_checklist, final_recommendations))
        
    conn.commit()
    conn.close()

def get_itinerary(trip_id):
    """Retrieves the itinerary and packing checklist for a given trip ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM itineraries WHERE trip_id = ?", (trip_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

# Expenses CRUD
def add_expense(trip_id, amount, category, description, date):
    """Adds a new expense item to a trip."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO expenses (trip_id, amount, category, description, date)
    VALUES (?, ?, ?, ?, ?)
    """, (trip_id, amount, category, description, date))
    expense_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return expense_id

def get_expenses(trip_id):
    """Retrieves all expenses associated with a given trip ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM expenses WHERE trip_id = ? ORDER BY date DESC, id DESC", (trip_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def delete_expense(expense_id):
    """Deletes an expense item by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()

def update_expense(expense_id, amount, category, description, date):
    """Updates an existing expense record."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE expenses 
    SET amount = ?, category = ?, description = ?, date = ?
    WHERE id = ?
    """, (amount, category, description, date, expense_id))
    conn.commit()
    conn.close()

def update_trip_total_spent(trip_id, amount):
    """Updates the total spent for a specific trip."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE trips 
    SET total_spent = ?
    WHERE id = ?
    """, (amount, trip_id))
    conn.commit()
    conn.close()

# Initialize the DB on import
init_db()
