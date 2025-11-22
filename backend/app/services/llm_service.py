import requests
from typing import List, Dict, Any, Optional
from app.config import settings


class LLMService:
    """Service for interacting with Ollama LLM."""
    
    def __init__(self):
        """Initialize LLM service."""
        self.ollama_url = f"{settings.OLLAMA_HOST}/api/generate"
        self.model = settings.OLLAMA_MODEL
    
    def generate(
        self,
        prompt: str,
        temperature: float = None,
        max_tokens: int = None
    ) -> str:
        """Generate text using Ollama."""
        if temperature is None:
            temperature = settings.LLM_TEMPERATURE
        if max_tokens is None:
            max_tokens = settings.LLM_MAX_TOKENS
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }
        
        try:
            response = requests.post(self.ollama_url, json=payload, timeout=600)
            response.raise_for_status()
            result = response.json()
            return result.get('response', '').strip()
        except requests.exceptions.RequestException as e:
            raise Exception(f"Error calling Ollama: {str(e)}")
    
    def answer_question(
        self,
        question: str,
        context_chunks: List[Dict[str, Any]],
        custom_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """Answer a question using RAG approach with optional custom prompt."""
        # Build context from chunks (without source labels)
        context = "\n\n".join([
            chunk['content']
            for chunk in context_chunks
        ])
        
        # Build base instructions
        base_instructions = """Instructions:
- Answer the question based ONLY on the information provided in the context above
- If the context doesn't contain enough information to answer the question, say "I don't have enough information in the knowledge base to answer this question."
- Be concise and specific
- Do NOT mention or reference sources, source numbers, or where the information came from
- Do NOT include phrases like "Based on the context" or "According to the information provided"
- Provide direct, clear answers without meta-commentary about the sources
- Do not make up information that is not in the context"""
        
        # Add custom prompt if provided
        if custom_prompt:
            custom_instructions = f"\n\nAdditional Instructions:\n{custom_prompt}"
        else:
            custom_instructions = ""
        
        # Build full prompt
        prompt = f"""You are a helpful assistant that answers questions based on the provided context from knowledge base documents.

Context:
{context}

Question: {question}

{base_instructions}{custom_instructions}

Answer:"""
        
        # Generate answer
        answer = self.generate(prompt)
        
        # Extract source information
        sources = []
        for chunk in context_chunks:
            source_info = f"Product: {chunk.get('product_id', 'Unknown')}"
            if chunk.get('metadata', {}).get('filename'):
                source_info += f" - {chunk['metadata']['filename']}"
            if source_info not in sources:
                sources.append(source_info)
        
        return {
            'answer': answer,
            'sources': sources[:3]  # Limit to top 3 sources
        }
    
    def check_health(self) -> bool:
        """Check if Ollama service is available."""
        try:
            response = requests.get(f"{settings.OLLAMA_HOST}/api/tags", timeout=5)
            return response.status_code == 200
        except Exception:
            return False


# Global instance
llm_service = LLMService()

