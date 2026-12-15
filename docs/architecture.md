

\# SecureRAG Architecture



```mermaid

flowchart TD

&#x20;   A\[User Question] --> B\[Prompt Injection Detection]

&#x20;   B -->|Suspicious| C\[Block Request]

&#x20;   B -->|Safe| D\[Generate Query Embedding]

&#x20;   D --> E\[Qdrant Vector Database]

&#x20;   E --> F\[Retrieve Relevant Documents]

&#x20;   F --> G\[Retrieved Document Security Check]

&#x20;   G -->|Suspicious| H\[Block Answer]

&#x20;   G -->|Safe| I\[Gemini 2.5 Flash]

&#x20;   I --> J\[Generate Answer]

&#x20;   J --> K\[Citation ID Validation]

&#x20;   K --> L\[Semantic Citation Verification]

&#x20;   L --> M\[Display Answer and Sources]

```



\## Workflow



1\. User submits a question.

2\. Security module checks the question.

3\. Gemini embeddings convert the question into a vector.

4\. Qdrant retrieves relevant document chunks.

5\. Retrieved documents are checked for malicious instructions.

6\. Gemini generates an answer using retrieved context.

7\. Citation IDs are validated.

8\. Semantic verification evaluates citation support.

9\. The answer and sources are displayed.



