
import re


def create_chunks(text, chunk_size=300, overlap=50):

    # Step 1: Split text into complete sentences
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())

    chunks = []
    current_chunk = ""

    # Step 2: Combine sentences into chunks
    for sentence in sentences:

        sentence = sentence.strip()

        if not sentence:
            continue

        # Check whether the sentence fits
        if len(current_chunk) + len(sentence) + 1 <= chunk_size:

            if current_chunk:
                current_chunk += " " + sentence
            else:
                current_chunk = sentence

        else:

            # Save the previous chunk
            if current_chunk:
                chunks.append(current_chunk)

            # Start a new chunk
            current_chunk = sentence

    # Step 3: Save the final chunk
    if current_chunk:
        chunks.append(current_chunk)

    return chunks
