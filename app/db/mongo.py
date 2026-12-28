"""MongoDB client, connection check, and call-document collections."""

from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.config import get_mongo_db_name, get_mongodb_uri

CALL_TRANSCRIPTS = "call_transcripts"
EXTRACTED_DETAILS = "extracted_details"
COLLECTIONS = (CALL_TRANSCRIPTS, EXTRACTED_DETAILS)


class MongoConnectionError(ConnectionError):
    """Raised when MongoDB cannot be reached. The message never includes the URI."""


def get_client() -> MongoClient:
    return MongoClient(get_mongodb_uri(), serverSelectionTimeoutMS=5000)


def get_database(client: MongoClient) -> Database:
    try:
        database = client.get_default_database()
    except PyMongoError:
        database = None
    if database is not None:
        return database
    return client[get_mongo_db_name()]


def check_mongo_connection(client: MongoClient | None = None) -> None:
    owns_client = client is None
    target = client or get_client()
    try:
        target.admin.command("ping")
    except PyMongoError as exc:
        raise MongoConnectionError(
            "MongoDB connection failed. Check MONGODB_URI and that MongoDB is running."
        ) from exc
    finally:
        if owns_client:
            target.close()


def ensure_collections(database: Database) -> None:
    existing = set(database.list_collection_names())
    for name in COLLECTIONS:
        if name not in existing:
            database.create_collection(name)
        database[name].create_index("appointment_id")
