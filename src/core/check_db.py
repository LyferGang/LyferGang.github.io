from src.core.database import BotwaveDB

db = BotwaveDB()
conn = db.get_connection()
cursor = conn.cursor()

# Check if tenants exists
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='tenants';")
result = cursor.fetchone()

if result:
    print("✅ Success! 'tenants' table is LIVE.")
    # Verify JPS Inc is there
    cursor.execute("SELECT * FROM tenants;")
    tenant = cursor.fetchone()
    print(f"🏢 Active Tenant: {tenant['name']} (ID: {tenant['id']})")
else:
    print("❌ Table still missing. Check src/core/database.py for errors."
