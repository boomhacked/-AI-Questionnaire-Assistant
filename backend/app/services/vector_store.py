import os
import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime
from app.config import settings


class VectorStore:
    """Manage vector embeddings and similarity search using ChromaDB."""
    
    def __init__(self):
        """Initialize ChromaDB client and embedding model."""
        # Ensure chroma directory exists
        os.makedirs(settings.CHROMA_DIR, exist_ok=True)
        
        # Initialize ChromaDB with persistent storage
        self.client = chromadb.PersistentClient(
            path=settings.CHROMA_DIR,
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Initialize embedding model
        self.embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL)
    
    def _get_collection_name(self, product_id: str) -> str:
        """Generate collection name for a product."""
        # ChromaDB collection names must be alphanumeric with underscores
        safe_name = "".join(c if c.isalnum() else "_" for c in product_id)
        return f"product_{safe_name}"
    
    def create_product_collection(self, product_id: str, product_name: str) -> None:
        """Create or get a collection for a product."""
        collection_name = self._get_collection_name(product_id)
        
        # Get or create collection
        self.client.get_or_create_collection(
            name=collection_name,
            metadata={
                "product_id": product_id,
                "product_name": product_name,
                "documents": "{}"  # JSON string of document metadata
            }
        )
    
    def add_documents(
        self,
        product_id: str,
        document_id: str,
        filename: str,
        chunks: List[str],
        metadata_list: Optional[List[Dict[str, Any]]] = None
    ) -> int:
        """Add document chunks to a product's collection with document tracking."""
        if not chunks:
            return 0
        
        collection_name = self._get_collection_name(product_id)
        collection = self.client.get_collection(collection_name)
        
        # Generate embeddings
        embeddings = self.embedding_model.encode(chunks).tolist()
        
        # Generate IDs
        ids = [str(uuid.uuid4()) for _ in chunks]
        
        # Prepare metadata with document tracking
        if metadata_list is None:
            metadata_list = []
        
        for i in range(len(chunks)):
            meta = metadata_list[i] if i < len(metadata_list) else {}
            meta.update({
                "chunk_index": i,
                "document_id": document_id,
                "filename": filename,
                "uploaded_at": datetime.now().isoformat()
            })
            if i >= len(metadata_list):
                metadata_list.append(meta)
            else:
                metadata_list[i] = meta
        
        # Add to collection
        collection.add(
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadata_list,
            ids=ids
        )
        
        # Update collection metadata with document info
        import json
        try:
            docs_meta = json.loads(collection.metadata.get("documents", "{}"))
        except:
            docs_meta = {}
        
        docs_meta[document_id] = {
            "filename": filename,
            "uploaded_at": datetime.now().isoformat(),
            "chunk_count": len(chunks)
        }
        
        collection.modify(metadata={
            **collection.metadata,
            "documents": json.dumps(docs_meta)
        })
        
        return len(chunks)
    
    def get_documents(self, product_id: str) -> List[Dict[str, Any]]:
        """Get list of documents for a product."""
        try:
            collection_name = self._get_collection_name(product_id)
            collection = self.client.get_collection(collection_name)
            
            import json
            docs_meta = json.loads(collection.metadata.get("documents", "{}"))
            
            documents = []
            for doc_id, doc_info in docs_meta.items():
                documents.append({
                    "document_id": doc_id,
                    "filename": doc_info["filename"],
                    "uploaded_at": doc_info["uploaded_at"],
                    "chunk_count": doc_info["chunk_count"]
                })
            
            # Sort by upload time (newest first)
            documents.sort(key=lambda x: x["uploaded_at"], reverse=True)
            return documents
        except Exception as e:
            print(f"Error getting documents for {product_id}: {str(e)}")
            return []
    
    def delete_document(self, product_id: str, document_id: str) -> int:
        """Delete a specific document from a product's collection."""
        try:
            collection_name = self._get_collection_name(product_id)
            collection = self.client.get_collection(collection_name)
            
            # Get all items with this document_id
            results = collection.get(
                where={"document_id": document_id}
            )
            
            if results['ids']:
                # Delete the chunks
                collection.delete(ids=results['ids'])
                chunks_deleted = len(results['ids'])
                
                # Update collection metadata
                import json
                docs_meta = json.loads(collection.metadata.get("documents", "{}"))
                if document_id in docs_meta:
                    del docs_meta[document_id]
                
                collection.modify(metadata={
                    **collection.metadata,
                    "documents": json.dumps(docs_meta)
                })
                
                return chunks_deleted
            return 0
        except Exception as e:
            print(f"Error deleting document {document_id}: {str(e)}")
            return 0
    
    def search(
        self,
        product_ids: List[str],
        query: str,
        top_k: int = None
    ) -> List[Dict[str, Any]]:
        """Search for relevant chunks across multiple products."""
        if top_k is None:
            top_k = settings.TOP_K_RESULTS
        
        # Generate query embedding
        query_embedding = self.embedding_model.encode([query])[0].tolist()
        
        all_results = []
        
        # Search in each product's collection
        for product_id in product_ids:
            try:
                collection_name = self._get_collection_name(product_id)
                collection = self.client.get_collection(collection_name)
                
                # Query the collection
                results = collection.query(
                    query_embeddings=[query_embedding],
                    n_results=top_k
                )
                
                # Format results
                if results['documents'] and results['documents'][0]:
                    for i, doc in enumerate(results['documents'][0]):
                        all_results.append({
                            'product_id': product_id,
                            'content': doc,
                            'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                            'distance': results['distances'][0][i] if results['distances'] else 0
                        })
            except Exception as e:
                print(f"Error searching product {product_id}: {str(e)}")
                continue
        
        # Sort by distance (lower is better)
        all_results.sort(key=lambda x: x['distance'])
        
        # Return top K overall
        return all_results[:top_k]
    
    def get_product_info(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Get information about a product's collection."""
        try:
            collection_name = self._get_collection_name(product_id)
            collection = self.client.get_collection(collection_name)
            
            documents = self.get_documents(product_id)
            
            return {
                'product_id': product_id,
                'product_name': collection.metadata.get('product_name', 'Unknown'),
                'total_chunks': collection.count(),
                'document_count': len(documents),
                'documents': documents
            }
        except Exception:
            return None
    
    def list_products(self) -> List[Dict[str, Any]]:
        """List all products in the vector store."""
        products = []
        collections = self.client.list_collections()
        
        for collection in collections:
            if collection.name.startswith('product_'):
                metadata = collection.metadata or {}
                product_id = metadata.get('product_id', collection.name)
                documents = self.get_documents(product_id)
                
                products.append({
                    'product_id': product_id,
                    'product_name': metadata.get('product_name', 'Unknown'),
                    'total_chunks': collection.count(),
                    'document_count': len(documents),
                    'documents': documents
                })
        
        return products
    
    def delete_product(self, product_id: str) -> bool:
        """Delete a product's collection."""
        try:
            collection_name = self._get_collection_name(product_id)
            self.client.delete_collection(collection_name)
            return True
        except Exception as e:
            print(f"Error deleting product {product_id}: {str(e)}")
            return False


# Global instance
vector_store = VectorStore()

