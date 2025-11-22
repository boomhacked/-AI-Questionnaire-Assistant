import os
import shutil
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from typing import List, Optional, Dict, Any
from app.models import QuestionnaireProcessRequest, QuestionnaireProcessResponse
from app.services.questionnaire_processor import questionnaire_processor
from app.services.vector_store import vector_store
from app.config import settings

router = APIRouter(prefix="/api/questionnaire", tags=["questionnaire"])


@router.post("/process", response_model=QuestionnaireProcessResponse)
async def process_questionnaire(
    file: UploadFile = File(...),
    product_ids: str = Form(...),  # Comma-separated list
    custom_prompt: Optional[str] = Form(None),
    question_column: Optional[str] = Form(None),
    answer_column: Optional[str] = Form(None)
):
    """Process a questionnaire file and generate answers with optional custom prompt."""
    try:
        # Parse product IDs
        product_id_list = [pid.strip() for pid in product_ids.split(",") if pid.strip()]
        
        if not product_id_list:
            raise HTTPException(
                status_code=400,
                detail="At least one product must be selected"
            )
        
        # Validate file type
        allowed_extensions = ['.csv', '.xlsx', '.xls', '.docx', '.doc']
        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
            )
        
        # Validate that products exist
        for product_id in product_id_list:
            info = vector_store.get_product_info(product_id)
            if not info:
                raise HTTPException(
                    status_code=404,
                    detail=f"Product {product_id} not found"
                )
        
        # Ensure upload directory exists
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        
        # Save uploaded file
        file_path = os.path.join(settings.UPLOAD_DIR, f"questionnaire_{file.filename}")
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Process questionnaire with optional custom prompt and column detection
        result = questionnaire_processor.process_questionnaire(
            file_path=file_path,
            product_ids=product_id_list,
            question_column=question_column,
            answer_column=answer_column,
            custom_prompt=custom_prompt
        )
        
        # Build response message
        message = f"Successfully processed {result['questions_processed']} questions"
        if result.get('detected_columns'):
            detected = result['detected_columns']
            message += f" (Auto-detected: Question='{detected['question_column']}', Answer='{detected['answer_column']}')"
        
        return QuestionnaireProcessResponse(
            success=result['success'],
            message=message,
            output_filename=result['output_filename'],
            questions_processed=result['questions_processed'],
            detected_columns=result.get('detected_columns')
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/preview/{filename}")
async def preview_questionnaire(filename: str) -> Dict[str, Any]:
    """Preview a processed questionnaire file."""
    try:
        file_path = os.path.join(settings.OUTPUT_DIR, filename)
        
        if not os.path.exists(file_path):
            raise HTTPException(
                status_code=404,
                detail="File not found"
            )
        
        # Read the file
        _, ext = os.path.splitext(filename)
        if ext == '.csv':
            import pandas as pd
            df = pd.read_csv(file_path)
        elif ext in ['.xlsx', '.xls']:
            import pandas as pd
            df = pd.read_excel(file_path)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format for preview")
        
        # Convert to list of dictionaries
        data = df.to_dict('records')
        columns = df.columns.tolist()
        
        return {
            "filename": filename,
            "columns": columns,
            "data": data,
            "row_count": len(data)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/re-prompt")
async def re_prompt_questionnaire(
    filename: str = Form(...),
    row_index: int = Form(...),
    question: str = Form(...),
    product_ids: str = Form(...),
    custom_prompt: Optional[str] = Form(None)
) -> Dict[str, Any]:
    """Re-generate answer for a specific question with new prompt."""
    try:
        file_path = os.path.join(settings.OUTPUT_DIR, filename)
        
        if not os.path.exists(file_path):
            raise HTTPException(
                status_code=404,
                detail="File not found"
            )
        
        # Parse product IDs
        product_id_list = [pid.strip() for pid in product_ids.split(",") if pid.strip()]
        
        # Search for relevant context
        context_chunks = vector_store.search(
            product_ids=product_id_list,
            query=question,
            top_k=settings.TOP_K_RESULTS
        )
        
        # Generate new answer
        if context_chunks:
            from app.services.llm_service import llm_service
            result = llm_service.answer_question(
                question=question,
                context_chunks=context_chunks,
                custom_prompt=custom_prompt
            )
            new_answer = result['answer']
        else:
            new_answer = "No relevant information found in the knowledge base."
        
        # Update the file
        _, ext = os.path.splitext(filename)
        if ext == '.csv':
            import pandas as pd
            df = pd.read_csv(file_path)
        elif ext in ['.xlsx', '.xls']:
            import pandas as pd
            df = pd.read_excel(file_path)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format")
        
        # Find answer column
        answer_col = None
        for col in df.columns:
            if 'answer' in col.lower() or 'response' in col.lower():
                answer_col = col
                break
        
        if not answer_col:
            raise HTTPException(status_code=400, detail="Could not find answer column")
        
        # Update the answer
        df.at[row_index, answer_col] = new_answer
        
        # Save the file
        if ext == '.csv':
            df.to_csv(file_path, index=False)
        else:
            df.to_excel(file_path, index=False)
        
        return {
            "success": True,
            "message": "Answer updated successfully",
            "new_answer": new_answer,
            "row_index": row_index
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/download/{filename}")
async def download_questionnaire(filename: str):
    """Download a processed questionnaire file."""
    try:
        file_path = os.path.join(settings.OUTPUT_DIR, filename)
        
        if not os.path.exists(file_path):
            raise HTTPException(
                status_code=404,
                detail="File not found"
            )
        
        # Determine media type
        _, ext = os.path.splitext(filename)
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if ext in ['.xlsx', '.xls'] else "text/csv"
        
        return FileResponse(
            path=file_path,
            media_type=media_type,
            filename=filename
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

