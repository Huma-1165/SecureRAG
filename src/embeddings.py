
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types


# Load environment variables from .env
load_dotenv()

# Get API key
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")

# Create Gemini client
client = genai.Client(api_key=api_key)


def generate_embedding(text, task_type="RETRIEVAL_DOCUMENT"):

    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=text,
        config=types.EmbedContentConfig(
            task_type=task_type
        )
    )

    # Get numerical vector
    vector = response.embeddings[0].values

    return vector
def generate_embeddings(texts, task_type="RETRIEVAL_DOCUMENT"):

    if not texts:
        return []

    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=texts,
        config=types.EmbedContentConfig(
            task_type=task_type,
            output_dimensionality=3072
        )
    )

    vectors = [
        embedding.values
        for embedding in response.embeddings
    ]

    if len(vectors) != len(texts):
        raise ValueError("Embedding count does not match input count.")

    for vector in vectors:
        if vector is None or len(vector) != 3072:
            raise ValueError("Invalid embedding dimension.")

    return vectors
