
"""MongoDB connection and collection management."""

import certifi
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.config import get_mongodb_uri, get_mongo_db_name

CALL_TRANSCRIPTS = "call_transcripts"
EXTRACTED_DETAILS = "extracted_details"

COLLECTIONS = (
    CALL_TRANSCRIPTS,
    EXTRACTED_DETAILS,
)


class MongoConnectionError(ConnectionError):
    pass


def get_client() -> MongoClient:
    try:
        return MongoClient(
            get_mongodb_uri(),
            tls=True,
            tlsCAFile=certifi.where(),
            serverSelectionTimeoutMS=10000,
            connectTimeoutMS=10000,
            socketTimeoutMS=20000,
        )
    except Exception as exc:
        raise MongoConnectionError(
            "Could not create MongoDB client."
        ) from exc


def get_database(client: MongoClient) -> Database:
    return client[get_mongo_db_name()]


def check_mongo_connection(client=None):
    owns_client = client is None
    target = client or get_client()

    try:
        target.admin.command("ping")
        return True

    except PyMongoError as exc:
        raise MongoConnectionError(
            "MongoDB connection failed. Check Atlas network access, "
            "URI, and TLS configuration."
        ) from exc

    finally:
        if owns_client:
            target.close()


def ensure_collections(database: Database):
    existing = set(database.list_collection_names())

    for name in COLLECTIONS:
        if name not in existing:
            database.create_collection(name)

        database[name].create_index(
            "appointment_id"
        )
