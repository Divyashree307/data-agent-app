import sqlite3
import os

def init_db(db_path):
    print(f"Initializing database at: {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create table for revenue
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS revenue (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        year INTEGER NOT NULL,
        quarter TEXT NOT NULL,
        month TEXT NOT NULL,
        revenue_amount REAL NOT NULL,
        cost_amount REAL NOT NULL,
        new_users INTEGER NOT NULL
    )
    ''')

    # Create table for users
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        email TEXT NOT NULL,
        status TEXT NOT NULL,
        plan TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    ''')

    # Create table for onboarding steps
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS onboarding_steps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        step_name TEXT NOT NULL,
        step_order INTEGER NOT NULL,
        users_completed INTEGER NOT NULL,
        description TEXT
    )
    ''')

    # Clear old data if table had records
    cursor.execute("DELETE FROM revenue")
    cursor.execute("DELETE FROM users")
    cursor.execute("DELETE FROM onboarding_steps")

    # Insert mock revenue data (2025 quarterly + monthly data)
    revenue_data = [
        (2025, 'Q1', 'January', 45000.0, 30000.0, 120),
        (2025, 'Q1', 'February', 48000.0, 31000.0, 145),
        (2025, 'Q1', 'March', 52000.0, 32000.0, 180),
        (2025, 'Q2', 'April', 58000.0, 35000.0, 210),
        (2025, 'Q2', 'May', 64000.0, 36000.0, 250),
        (2025, 'Q2', 'June', 71000.0, 38000.0, 310),
        (2025, 'Q3', 'July', 78000.0, 42000.0, 350),
        (2025, 'Q3', 'August', 82000.0, 43000.0, 380),
        (2025, 'Q3', 'September', 89000.0, 45000.0, 440),
        (2025, 'Q4', 'October', 96000.0, 48000.0, 490),
        (2025, 'Q4', 'November', 105000.0, 50000.0, 580),
        (2025, 'Q4', 'December', 120000.0, 52000.0, 700)
    ]
    cursor.executemany('''
    INSERT INTO revenue (year, quarter, month, revenue_amount, cost_amount, new_users)
    VALUES (?, ?, ?, ?, ?, ?)
    ''', revenue_data)

    # Insert mock user data
    users_data = [
        ('alice_tech', 'alice@example.com', 'active', 'premium', '2025-01-15'),
        ('bob_builder', 'bob@example.com', 'active', 'free', '2025-01-20'),
        ('charlie_data', 'charlie@example.com', 'active', 'enterprise', '2025-02-05'),
        ('dan_dev', 'dan@example.com', 'inactive', 'free', '2025-02-12'),
        ('eva_growth', 'eva@example.com', 'active', 'premium', '2025-02-28'),
        ('frank_admin', 'frank@example.com', 'active', 'enterprise', '2025-03-01'),
        ('grace_hustle', 'grace@example.com', 'pending', 'free', '2025-03-10'),
        ('helen_scale', 'helen@example.com', 'active', 'premium', '2025-03-15'),
        ('ian_cloud', 'ian@example.com', 'active', 'free', '2025-04-02'),
        ('julia_stats', 'julia@example.com', 'active', 'enterprise', '2025-04-18')
    ]
    cursor.executemany('''
    INSERT INTO users (username, email, status, plan, created_at)
    VALUES (?, ?, ?, ?, ?)
    ''', users_data)

    # Insert mock onboarding steps
    onboarding_data = [
        ('1. User Signup', 1, 1000, 'User creates a new account on the platform'),
        ('2. Email Verification', 2, 850, 'User verifies their email address via link'),
        ('3. Profile Customization', 3, 620, 'User fills details and selects preferences'),
        ('4. First Query Execution', 4, 450, 'User executes their first database insight query'),
        ('5. Subscription Upgrade', 5, 120, 'User upgrades to Premium or Enterprise plan')
    ]
    cursor.executemany('''
    INSERT INTO onboarding_steps (step_name, step_order, users_completed, description)
    VALUES (?, ?, ?, ?)
    ''', onboarding_data)

    conn.commit()
    conn.close()
    print("Database initialized successfully with mock tables.")

if __name__ == "__main__":
    db_file = os.path.join(os.path.dirname(__file__), "data.db")
    init_db(db_file)