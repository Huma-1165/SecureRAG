
from qdrant_store import client, COLLECTION_NAME
from embeddings import generate_embedding
from answer_generator import generate_answer
from security import detect_prompt_injection
from citation_validator import (
    validate_citations,
    verify_citation_support
)
from qdrant_client.models import (
    Filter,
    FieldCondition,
    MatchAny
)


def search_documents(question, limit=3, allowed_sources=None):

    # Step 1: Check the user's question for prompt injection.
    security_result = detect_prompt_injection(question)

    if security_result["is_suspicious"]:
        return {
            "status": "blocked_user_prompt",
            "answer": (
                "Your request was blocked because it contains "
                "potentially malicious instructions."
            ),
            "security_alert": security_result,
            "citation_result": None,
            "semantic_result": None,
            "retrieved_sources": []
        }

    # Step 2: Restrict web searches to uploaded documents.
    # An empty list means no documents are available.
    if allowed_sources is not None and not allowed_sources:
        return {
            "status": "no_documents",
            "answer": "No documents have been uploaded yet.",
            "security_alert": None,
            "citation_result": None,
            "semantic_result": None,
            "retrieved_sources": []
        }

    # Step 3: Generate query embedding.
    query_vector = generate_embedding(
        question,
        task_type="RETRIEVAL_QUERY"
    )

    # Step 4: Build Qdrant source filter.
    query_filter = None

    if allowed_sources is not None:
        query_filter = Filter(
            must=[
                FieldCondition(
                    key="source",
                    match=MatchAny(any=allowed_sources)
                )
            ]
        )

    # Step 5: Retrieve relevant chunks.
    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=query_filter,
        limit=limit,
        with_payload=True
    ).points

    retrieved_chunks = []

    for result in results:
        payload = result.payload or {}

        retrieved_chunks.append({
            "text": payload.get("text", ""),
            "page": payload.get("page", 1),
            "chunk_id": payload.get("chunk_id", ""),
            "source": payload.get("source", "Unknown"),
            "score": result.score
        })

    # Step 6: Check whether documents were found.
    if not retrieved_chunks:
        return {
            "status": "no_documents",
            "answer": "No relevant documents were found.",
            "security_alert": None,
            "citation_result": None,
            "semantic_result": None,
            "retrieved_sources": []
        }

    # Step 7: Check retrieved documents for prompt injection.
    for chunk in retrieved_chunks:

        document_security = detect_prompt_injection(
            chunk["text"]
        )

        if document_security["is_suspicious"]:
            return {
                "status": "blocked_retrieved_document",
                "answer": (
                    "The retrieved content contains potentially "
                    "malicious instructions. The answer was blocked."
                ),
                "security_alert": {
                    "source": chunk["source"],
                    "chunk_id": chunk["chunk_id"],
                    "matched_patterns": (
                        document_security.get("matched_patterns", [])
                    )
                },
                "citation_result": None,
                "semantic_result": None,
                "retrieved_sources": retrieved_chunks
            }

    # Step 8: Generate answer.
    answer = generate_answer(
        question,
        retrieved_chunks
    )

    if not answer:
        return {
            "status": "answer_generation_failed",
            "answer": "Answer generation failed. Please try again.",
            "security_alert": None,
            "citation_result": None,
            "semantic_result": None,
            "retrieved_sources": retrieved_chunks
        }

    # Step 9: Validate citation IDs.
    citation_result = validate_citations(
        answer,
        retrieved_chunks
    )

    semantic_result = {
        "status": "skipped",
        "reason": "Citation IDs must be valid first.",
        "results": []
    }

    # Step 10: Verify semantic citation support.
    if citation_result["is_valid"]:

        verification = verify_citation_support(
            answer,
            retrieved_chunks
        )

        if verification.get("verification_error"):

            semantic_result = {
                "status": "unavailable",
                "results": []
            }

        else:

            verification_results = verification.get(
                "results", []
            )

            if not verification_results:

                semantic_result = {
                    "status": "incomplete",
                    "results": []
                }

            else:

                all_supported = all(
                    item.get("supported") is True
                    for item in verification_results
                )

                semantic_result = {
                    "status": (
                        "passed" if all_supported else "failed"
                    ),
                    "results": verification_results
                }

    # Step 11: Return structured results for Flask.
    return {
        "status": "success",
        "answer": answer,
        "security_alert": None,
        "citation_result": citation_result,
        "semantic_result": semantic_result,
        "retrieved_sources": retrieved_chunks
    }


# Terminal testing.
# This test intentionally searches all indexed documents.
if __name__ == "__main__":

    try:
        question = (
            "What documents are required for the application?"
        )

        result = search_documents(question)

        print("\nGenerated Answer:")
        print("------------------")
        print(result["answer"])

        print("\nCitation Validation:")
        print("------------------")
        print(result["citation_result"])

        print("\nSemantic Verification:")
        print("----------------------")
        print(result["semantic_result"])

        print("\nRetrieved Sources:")
        print("------------------")

        for source in result["retrieved_sources"]:
            print(source)

        print("\nStatus:", result["status"])

    finally:
        client.close()
