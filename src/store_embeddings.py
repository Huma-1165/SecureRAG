
import json
from pathlib import Path

from qdrant_client.models import PointStruct
from qdrant_store import client, COLLECTION_NAME, create_collection

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "data" / "embedded_chunks.json"


def store_embeddings():

    create_collection()

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    points = []

    for chunk in chunks:

        point = PointStruct(
            id=chunk["chunk_id"],
            vector=chunk["embedding"],
            payload={
                "chunk_id": chunk["chunk_id"],
                "page": chunk["page"],
                "source": chunk["source"],
                "text": chunk["text"]
            }
        )

        points.append(point)

    client.upsert(
        collection_name=COLLECTION_NAME,
        points=points
    )

    print("\nEmbeddings stored successfully!")
    print("Total points uploaded:", len(points))


if __name__ == "__main__":

    try:
        store_embeddings()

    finally:
        client.close()
