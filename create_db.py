import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

def create_db():
    try:
        conn = psycopg2.connect(
            dbname="postgres",
            user="postgres",
            password="Rakesh@2007",
            host="localhost"
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        # Check if db exists
        cursor.execute("SELECT 1 FROM pg_catalog.pg_database WHERE datname = 'wallet_db'")
        exists = cursor.fetchone()
        
        if not exists:
            print("Creating database wallet_db...")
            cursor.execute("CREATE DATABASE wallet_db")
            print("Database created successfully.")
        else:
            print("Database wallet_db already exists.")
            
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error creating database: {e}")

if __name__ == "__main__":
    create_db()
