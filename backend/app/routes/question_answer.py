from fastapi import APIRouter, HTTPException
from app.models import QuestionRequest, QuestionResponse
from app.services.vector_store import vector_store
from app.services.llm_service import llm_service
from app.config import settings

router = APIRouter(prefix="/api/qa", tags=["question-answer"])


@router.post("/ask", response_model=QuestionResponse)
async def ask_question(request: QuestionRequest):
    """Ask a single question using selected product knowledge bases."""
    try:
        # Validate product IDs
        if not request.product_ids:
            raise HTTPException(
                status_code=400,
                detail="At least one product must be selected"
            )
        
        # Validate that products exist
        for product_id in request.product_ids:
            info = vector_store.get_product_info(product_id)
            if not info:
                raise HTTPException(
                    status_code=404,
                    detail=f"Product {product_id} not found"
                )
        
        # Search for relevant context
        context_chunks = vector_store.search(
            product_ids=request.product_ids,
            query=request.question,
            top_k=settings.TOP_K_RESULTS
        )
        
        if not context_chunks:
            return QuestionResponse(
                question=request.question,
                answer="No relevant information found in the selected knowledge bases.",
                sources=[]
            )
        
        # Generate answer
        result = llm_service.answer_question(
            question=request.question,
            context_chunks=context_chunks
        )
        
        return QuestionResponse(
            question=request.question,
            answer=result['answer'],
            sources=result['sources']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def check_health():
    """Check if the LLM service is available."""
    try:
        is_healthy = llm_service.check_health()
        
        if not is_healthy:
            raise HTTPException(
                status_code=503,
                detail="LLM service is not available"
            )
        
        return {"status": "healthy", "model": settings.OLLAMA_MODEL}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

