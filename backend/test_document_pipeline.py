from services.chunker import chunk_text
from services.embedding import generate_embeddings
from services.document_processor import extract_text

sample_text = """
KubeAI Enterprise is an enterprise knowledge assistant.
It uses FastAPI, PostgreSQL, Qdrant and Streamlit.
The platform implements retrieval augmented generation.
"""

text = extract_text("sample.txt", sample_text.encode("utf-8-sig"))

print("Extracted text:", text)

chunks = chunk_text(
    text,
    chunk_size=10,
    chunk_overlap=2,
)

print("Chunks:")
for index, chunk in enumerate(chunks):
    print(index, chunk)

embeddings = generate_embeddings(chunks)

print("\nNumber of embeddings:", len(embeddings))
print("Embedding dimensions:", len(embeddings[0]))