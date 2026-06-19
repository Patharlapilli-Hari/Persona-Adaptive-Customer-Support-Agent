import os
from pathlib import Path
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from google import genai
import chromadb
from src.config import (
    CHROMA_DB_DIR,
    COLLECTION_NAME,
    EMBEDDING_MODEL,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    GEMINI_API_KEY
)

class LocalRAGPipeline:
    def __init__(self, db_dir=CHROMA_DB_DIR):
        self.client = genai.Client(api_key=GEMINI_API_KEY or "")
        self.chroma_client = chromadb.PersistentClient(path=db_dir)
        # Use Cosine Similarity for distance calculation (distance = 1.0 - cosine_similarity)
        self.collection = self.chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )

    def get_embedding(self, text: str) -> list:
        """Helper to call Gemini Embedding models."""
        response = self.client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=text
        )
        return response.embeddings[0].values

    def ingest_document(self, doc_name: str, content: str):
        """Split document and add the chunks to the vector database."""
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE, 
            chunk_overlap=CHUNK_OVERLAP
        )
        chunks = splitter.split_text(content)

        for idx, chunk in enumerate(chunks):
            embedding = self.get_embedding(chunk)
            chunk_id = f"{doc_name}_chunk_{idx}"

            self.collection.add(
                ids=[chunk_id],
                embeddings=[embedding],
                metadatas=[{"source": doc_name, "chunk_index": idx}],
                documents=[chunk]
            )

    def load_and_index_directory(self, data_dir: str, force_reload: bool = False):
        """
        Scans data_dir, parses text/md/pdf files, and indexes them in ChromaDB.
        If force_reload is True, clears the collection first.
        If force_reload is False, only indexes if the collection is empty.
        """
        data_path = Path(data_dir)
        if not data_path.exists():
            print(f"Data directory {data_dir} does not exist.")
            return

        if force_reload:
            try:
                self.chroma_client.delete_collection(name=COLLECTION_NAME)
            except Exception:
                pass
            self.collection = self.chroma_client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"}
            )
        elif self.collection.count() > 0:
            print("Collection already contains indexed documents. Skipping index step.")
            return

        # Scan for files
        files = list(data_path.glob("**/*"))
        for file_path in files:
            if file_path.is_dir():
                continue
            
            ext = file_path.suffix.lower()
            doc_name = file_path.name
            print(f"Parsing and indexing file: {doc_name}")
            
            content = ""
            if ext in [".txt", ".md"]:
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                except Exception as e:
                    print(f"Error reading file {file_path}: {e}")
            elif ext == ".pdf":
                try:
                    reader = PdfReader(str(file_path))
                    pdf_text = ""
                    for page in reader.pages:
                        extracted = page.extract_text()
                        if extracted:
                            pdf_text += extracted + "\n"
                    content = pdf_text
                except Exception as e:
                    print(f"Error parsing PDF file {file_path}: {e}")
            else:
                print(f"Skipping unsupported file type: {doc_name}")
                continue

            if content.strip():
                self.ingest_document(doc_name, content)
                print(f"Successfully indexed {doc_name} into database.")

    def retrieve_context(self, query: str, top_k: int = 3) -> list:
        """Perform search based on cosine similarity scores."""
        if self.collection.count() == 0:
            return []

        query_vector = self.get_embedding(query)

        results = self.collection.query(
            query_embeddings=[query_vector],
            n_results=top_k
        )

        retrieved_items = []
        if results and results['documents'] and len(results['documents'][0]) > 0:
            for i in range(len(results['documents'][0])):
                # Since we configure hnsw:space to "cosine", Chroma returns cosine distance
                # Cosine Similarity = 1.0 - Cosine Distance
                distance = results['distances'][0][i] if results['distances'] else 0.0
                similarity_score = 1.0 - distance
                
                retrieved_items.append({
                    "text": results['documents'][0][i],
                    "source": results['metadatas'][0][i]['source'],
                    "score": max(0.0, min(1.0, similarity_score))  # clamp between 0 and 1
                })
        return retrieved_items
