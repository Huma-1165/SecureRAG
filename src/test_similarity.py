
from embeddings import generate_embedding
from similarity import cosine_similarity


sentence_1 = "Students can apply for scholarships."

sentence_2 = "Financial assistance is available for eligible students."

sentence_3 = "The weather is very hot today."


vector_1 = generate_embedding(sentence_1)
vector_2 = generate_embedding(sentence_2)
vector_3 = generate_embedding(sentence_3)


score_1 = cosine_similarity(vector_1, vector_2)

score_2 = cosine_similarity(vector_1, vector_3)


print("Sentence 1 and Sentence 2:")
print(score_1)

print("\nSentence 1 and Sentence 3:")
print(score_2)
