
from pathlib import Path

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "data" / "qdrant_storage"

COLLECTION_NAME = "securerag_documents"

VECTOR_SIZE = 3072

client = QdrantClient(path=str(DB_PATH))


def create_collection():

    if client.collection_exists(COLLECTION_NAME):

        print("Collection already exists.")

    else:

        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=VECTOR_SIZE,
                distance=Distance.COSINE
            )
        )

        print("Collection created successfully!")


def reset_collection():

    if client.collection_exists(COLLECTION_NAME):

        client.delete_collection(COLLECTION_NAME)

        print("Old collection deleted.")

    create_collection()

    print("New collection created.")

def close_client():
    """Close the Qdrant client and release local storage resources."""
    client.close()
    print("Qdrant client closed successfully.")
