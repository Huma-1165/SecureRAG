SecureRAG – Secure and Controlled Retrieval-Augmented Generation



SecureRAG is a Python-based Retrieval-Augmented Generation (RAG) project designed to explore safer and more controlled AI question-answering systems.



It retrieves relevant information from a local document collection and uses Google's Gemini model to generate answers. It also includes security checks for suspicious prompts and retrieved documents, along with citation validation.



Features



Document Processing: Extracts, cleans, and divides documents into smaller chunks.



Semantic Search: Uses Gemini embeddings to represent text and retrieve relevant information.



Vector Database: Stores and searches document embeddings using Qdrant.



AI Answer Generation: Uses Gemini 2.5 Flash to generate answers based on retrieved context.



Prompt Injection Detection: Checks user questions and retrieved documents for suspicious instructions.



Citation Validation: Checks citation references and evaluates whether cited sources support generated claims.



Security Evaluation: Includes automated tests for important security and RAG behaviours.



Technology Stack



Python



Google Gemini API



Gemini Embeddings



Qdrant



NumPy



python-dotenv



Pytest / unittest



Project Structure



SecureRAG/

├── data/

│   └── documents/

├── docs/

├── research/

├── screenshots/

├── src/

├── tests/

├── .env.example

├── .gitignore

├── requirements.txt

├── SECURITY\_EVALUATION.md

└── README.md



Installation



Clone this repository:



git clone YOUR\_GITHUB\_REPOSITORY\_URL

cd SecureRAG



Create and activate a virtual environment:



python -m venv .venv



Windows PowerShell:



.venv\\Scripts\\Activate.ps1



Install dependencies:



pip install -r requirements.txt



Create your .env file using .env.example as a template:



GEMINI\_API\_KEY=your\_gemini\_api\_key\_here



Replace the placeholder with your own Gemini API key. Never commit your actual .env file.



Add your own source documents to data/documents/ and follow the document processing workflow in the source code.



Running the Project



Run the document processing and indexing scripts as required by the project workflow. To test the question-answering system:



python src/search\_document.py



Running Security Tests



Run the automated test suite:



python -m unittest discover -s tests -p "test\_\*.py" -v



Current evaluation result: 9 tests passed, 0 failed.



See SECURITY\_EVALUATION.md for the evaluation details.



Screenshots



Security Test Results







RAG Generated Answer and Citations







Prompt Injection Detection







Project Objective



The objective of SecureRAG is to explore how retrieval-based AI systems can be designed with additional security checks, source attribution, and controlled use of retrieved information.



Limitations



This is an educational and portfolio project. Its security checks and evaluation tests do not establish production-level security or guarantee protection against all prompt injection attacks.



Author



Huma Iftikhar



BS Computer Science



National Textile University, Faisalabad

