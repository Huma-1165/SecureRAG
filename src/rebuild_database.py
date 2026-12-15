
from qdrant_store import client, reset_collection
from store_embeddings import store_embeddings


if __name__ == "__main__":

    try:

        print("Starting database rebuild...\n")

        # Delete old vectors and create a fresh collection
        reset_collection()

        # Insert newly generated embeddings
        store_embeddings()

        print("\nDatabase rebuild completed!")

    finally:

        client.close()

        print("Qdrant connection closed.")
