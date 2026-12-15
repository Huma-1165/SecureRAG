from chunker import create_chunks

text = """
Applicants must submit official university transcripts.
Applicants must provide a statement of purpose.
Alternatively, Saudi applicants may provide a national ID card.
All supporting documents submitted as part of your application,
including academic transcripts, must be in English.
"""

chunks = create_chunks(text)

for i, chunk in enumerate(chunks, start=1):
    print(f"\nChunk {i}:")
    print(chunk)