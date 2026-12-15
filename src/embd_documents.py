
import json
from pathlib import Path

from embeddings import generate_embedding

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "data" / "processed_chunks.json"
OUTPUT_FILE = BASE_DIR / "data" / "embedded_chunks.json"


def generate_document_embeddings():

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    embedded_chunks = []

    for index, chunk in enumerate(chunks, start=1):

        print(f"Embedding chunk: {index}/{len(chunks)}")

        vector = generate_embedding(
            chunk["text"],
            task_type="RETRIEVAL_DOCUMENT"
        )

        embedded_chunks.append({
            "chunk_id": chunk["chunk_id"],
            "page": chunk["page"],
            "source": chunk["source"],
            "text": chunk["text"],
            "embedding": vector
        })

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:

        json.dump(
            embedded_chunks,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nAll embeddings generated!")
    print("Total chunks:", len(embedded_chunks))
    print("Saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    generate_document_embeddings()
