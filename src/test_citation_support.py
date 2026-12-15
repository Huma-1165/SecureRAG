
from citation_validator import verify_citation_support


answer = """
Applicants must submit official university
transcripts [D2].
"""

retrieved_chunks = [
    {
        "source": "admission.txt",
        "page": 1,
        "text": """
        Applicants must submit official university
        transcripts.
        """
    },
    {
        "source": "accommodation.txt",
        "page": 2,
        "text": """
        Graduate students can access furnished
        accommodation facilities.
        """
    }
]

print("INCORRECT CITATION TEST")
print("=" * 45)

result = verify_citation_support(
    answer,
    retrieved_chunks
)

print(result)
