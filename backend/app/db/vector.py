import os
import chromadb
from chromadb.config import Settings

class VectorStore:
    def __init__(self):
        api_key = os.getenv("CHROMADB_API_KEY")
        tenant = os.getenv("CHROMADB_TENANT")
        database = os.getenv("CHROMADB_DATABASE")
        
        if api_key and tenant and database:
            try:
                self.client = chromadb.CloudClient(
                    api_key=api_key,
                    tenant=tenant,
                    database=database
                )
                self.collection = self.client.get_or_create_collection(name="interview_questions")
                print("Connected to ChromaDB Cloud")
            except Exception as e:
                print(f"Failed to connect to ChromaDB: {e}")
                self.client = None
        else:
            print("ChromaDB credentials missing, skipping vector store.")
            self.client = None

    def add_question(self, question: str, role: str, difficulty: str):
        if not self.client:
            return
            
        try:
            # Simple ID generation
            import uuid
            q_id = str(uuid.uuid4())
            
            self.collection.add(
                documents=[question],
                metadatas=[{"role": role, "difficulty": difficulty}],
                ids=[q_id]
            )
        except Exception as e:
            print(f"Error adding to ChromaDB: {e}")

    def query_similar(self, query_text: str, n_results: int = 1):
        if not self.client:
            return []
            
        try:
            results = self.collection.query(
                query_texts=[query_text],
                n_results=n_results
            )
            return results['documents'][0]
        except Exception as e:
            print(f"Error querying ChromaDB: {e}")
            return []

# Global instance
vector_store = VectorStore()
