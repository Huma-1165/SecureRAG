from embeddings import generate_embedding


text = "Students can apply for scholarships based on academic performance."

vector = generate_embedding(text)

print("Embedding generated successfully!")

print("Vector dimensions:", len(vector))

print("First 10 numbers:")
print(vector[:10])
