
from app.db.mongo import (
    get_client,
    get_database,
    check_mongo_connection,
    ensure_collections,
)

print("Starting MongoDB connection test...")

client = None

try:
    client = get_client()

    print("Connecting to MongoDB...")

    check_mongo_connection(client)

    print("SUCCESS: MongoDB connected!")

    db = get_database(client)

    print("Database:", db.name)

    ensure_collections(db)

    print("Collections created successfully:")

    for name in db.list_collection_names():
        print("-", name)

    print("\nMongoDB setup completed!")

except Exception as error:
    print("\nMONGODB CONNECTION FAILED")
    print("Error:", repr(error))

finally:
    if client:
        client.close()
