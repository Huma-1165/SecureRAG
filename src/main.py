
import json
from pathlib import Path
from pypdf import PdfReader

from text_cleaner import clean_text
from chunker import create_chunks


BASE_DIR = Path(__file__).resolve().parent.parent

DOCUMENTS_DIR = BASE_DIR / "data" / "documents"
OUTPUT_FILE = BASE_DIR / "data" / "processed_chunks.json"


def extract_text_from_file(file_path):

    if file_path.suffix.lower() == ".pdf":

        reader = PdfReader(str(file_path))

        pages = []

        for page_number, page in enumerate(reader.pages, start=1):

            text = page.extract_text() or ""

            pages.append({
                "page": page_number,
                "text": text
            })

        return pages

    elif file_path.suffix.lower() == ".txt":

        with open(file_path, "r", encoding="utf-8") as file:

            text = file.read()

        return [{
            "page": 1,
            "text": text
        }]

    else:
        return []


def main():

    all_chunks = []

    for file_path in DOCUMENTS_DIR.iterdir():

        if file_path.suffix.lower() not in [".pdf", ".txt"]:
            continue

        print(f"\nProcessing: {file_path.name}")

        pages = extract_text_from_file(file_path)

        for page in pages:

            cleaned_text = clean_text(page["text"])

            chunks = create_chunks(cleaned_text)

            for index, chunk in enumerate(chunks, start=1):

                all_chunks.append({
                    "chunk_id": len(all_chunks) + 1,
                    "page": page["page"],
                    "source": file_path.name,
                    "text": chunk
                })

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:

        json.dump(all_chunks, file, indent=4, ensure_ascii=False)

    print("\nProcessing completed!")
    print("Total chunks:", len(all_chunks))
    print("Saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
