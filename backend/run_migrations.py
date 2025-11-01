
#!/usr/bin/env python3
"""
Migration runner for FVS-Agent memory system.
Automatically runs SQL migrations in order.
"""

import os
import sys
from pathlib import Path
import psycopg2
from psycopg2 import sql
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def get_db_connection():
    """Create database connection from environment variables."""
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'localhost'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'fvs_agent'),
        user=os.getenv('POSTGRES_USER', 'postgres'),
        password=os.getenv('POSTGRES_PASSWORD', '')
    )

def create_database_if_not_exists():
    """Create the database if it doesn't exist."""
    try:
        # Connect to default postgres database
        conn = psycopg2.connect(
            host=os.getenv('POSTGRES_HOST', 'localhost'),
            port=os.getenv('POSTGRES_PORT', '5432'),
            database='postgres',
            user=os.getenv('POSTGRES_USER', 'postgres'),
            password=os.getenv('POSTGRES_PASSWORD', '')
        )
        conn.autocommit = True
        cursor = conn.cursor()
        
        db_name = os.getenv('POSTGRES_DB', 'fvs_agent')
        
        # Check if database exists
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (db_name,)
        )
        
        if not cursor.fetchone():
            print(f"Creating database: {db_name}")
            cursor.execute(sql.SQL("CREATE DATABASE {}").format(
                sql.Identifier(db_name)
            ))
            print(f"✓ Database {db_name} created successfully")
        else:
            print(f"✓ Database {db_name} already exists")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"✗ Error creating database: {e}")
        return False

def check_pgvector_installed(cursor):
    """Check if pgvector extension is available."""
    cursor.execute(
        "SELECT 1 FROM pg_available_extensions WHERE name = 'vector'"
    )
    return cursor.fetchone() is not None

def run_migration(cursor, migration_file):
    """Run a single migration file."""
    try:
        print(f"\nRunning migration: {migration_file.name}")
        
        with open(migration_file, 'r') as f:
            sql_content = f.read()
        
        # Execute the migration
        cursor.execute(sql_content)
        
        print(f"✓ Successfully applied {migration_file.name}")
        return True
        
    except Exception as e:
        print(f"✗ Error running migration {migration_file.name}: {e}")
        return False

def create_migrations_table(cursor):
    """Create table to track migrations."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            id SERIAL PRIMARY KEY,
            migration_name VARCHAR(255) UNIQUE NOT NULL,
            applied_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
        )
    """)

def is_migration_applied(cursor, migration_name):
    """Check if a migration has already been applied."""
    cursor.execute(
        "SELECT 1 FROM schema_migrations WHERE migration_name = %s",
        (migration_name,)
    )
    return cursor.fetchone() is not None

def record_migration(cursor, migration_name):
    """Record that a migration has been applied."""
    cursor.execute(
        "INSERT INTO schema_migrations (migration_name) VALUES (%s)",
        (migration_name,)
    )

def main():
    """Main migration runner."""
    print("=" * 60)
    print("FVS-Agent Memory System - Database Migration Runner")
    print("=" * 60)
    
    # Step 1: Create database if needed
    if not create_database_if_not_exists():
        print("\n✗ Failed to create/verify database")
        sys.exit(1)
    
    # Step 2: Connect to database
    try:
        print("\nConnecting to database...")
        conn = get_db_connection()
        conn.autocommit = False
        cursor = conn.cursor()
        print("✓ Connected successfully")
    except Exception as e:
        print(f"✗ Failed to connect to database: {e}")
        print("\nPlease ensure PostgreSQL is running and credentials are correct.")
        sys.exit(1)
    
    # Step 3: Check pgvector
    print("\nChecking pgvector extension...")
    if not check_pgvector_installed(cursor):
        print("✗ pgvector extension is not installed!")
        print("\nPlease install pgvector:")
        print("  https://github.com/pgvector/pgvector#installation")
        cursor.close()
        conn.close()
        sys.exit(1)
    print("✓ pgvector is available")
    
    # Step 4: Create migrations tracking table
    try:
        create_migrations_table(cursor)
        conn.commit()
    except Exception as e:
        print(f"✗ Failed to create migrations table: {e}")
        conn.rollback()
        cursor.close()
        conn.close()
        sys.exit(1)
    
    # Step 5: Find and run migrations
    migrations_dir = Path(__file__).parent / 'migrations'
    
    if not migrations_dir.exists():
        print(f"✗ Migrations directory not found: {migrations_dir}")
        cursor.close()
        conn.close()
        sys.exit(1)
    
    # Get all .sql files sorted by name
    migration_files = sorted(migrations_dir.glob('*.sql'))
    
    if not migration_files:
        print("No migration files found")
        cursor.close()
        conn.close()
        return
    
    print(f"\nFound {len(migration_files)} migration file(s)")
    
    # Run each migration
    applied_count = 0
    skipped_count = 0
    
    for migration_file in migration_files:
        migration_name = migration_file.name
        
        # Check if already applied
        if is_migration_applied(cursor, migration_name):
            print(f"\n⊘ Skipping {migration_name} (already applied)")
            skipped_count += 1
            continue
        
        # Run migration
        try:
            if run_migration(cursor, migration_file):
                record_migration(cursor, migration_name)
                conn.commit()
                applied_count += 1
            else:
                conn.rollback()
                print(f"\n✗ Migration failed, rolling back...")
                break
        except Exception as e:
            conn.rollback()
            print(f"\n✗ Error during migration: {e}")
            break
    
    # Summary
    print("\n" + "=" * 60)
    print("Migration Summary")
    print("=" * 60)
    print(f"Applied: {applied_count}")
    print(f"Skipped: {skipped_count}")
    print(f"Total:   {len(migration_files)}")
    
    if applied_count > 0:
        print("\n✓ Migrations completed successfully!")
        
        # Show statistics
        try:
            cursor.execute("SELECT * FROM get_memory_stats()")
            stats = cursor.fetchall()
            
            print("\nMemory System Statistics:")
            print("-" * 60)
            print(f"{'Table':<20} {'Rows':<10} {'Total Size':<15}")
            print("-" * 60)
            for stat in stats:
                print(f"{stat[0]:<20} {stat[1]:<10} {stat[2]:<15}")
            
        except Exception as e:
            print(f"Note: Could not fetch statistics: {e}")
    
    # Cleanup
    cursor.close()
    conn.close()
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    main()
