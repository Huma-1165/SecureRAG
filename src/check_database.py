
from qdrant_store import client, COLLECTION_NAME

try:
    info = client.get_collection(COLLECTION_NAME)

    print("Collection:", COLLECTION_NAME)
    print("Total stored vectors:", info.points_count)
    print("Vector configuration:")
    print(info.config.params.vectors)

finally:
    client.close()
    print("\nQdrant connection closed.")
