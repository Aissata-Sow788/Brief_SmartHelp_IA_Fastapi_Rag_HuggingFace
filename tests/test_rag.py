

from app.services.rag_service import load_chunks

chunks = load_chunks("app/documents/faq_cgv.txt")
print(len(chunks))
print(chunks[0])