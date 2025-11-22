from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class QuestionRequest(BaseModel):
    question: str
    product_ids: List[str]


class QuestionResponse(BaseModel):
    question: str
    answer: str
    sources: List[str]


class DocumentInfo(BaseModel):
    document_id: str
    filename: str
    uploaded_at: str
    chunk_count: int


class ProductInfo(BaseModel):
    product_id: str
    product_name: str
    document_count: int
    total_chunks: int
    documents: List[DocumentInfo] = []


class UploadResponse(BaseModel):
    success: bool
    message: str
    product_id: str
    product_name: str
    document_id: str
    filename: str
    chunks_created: int


class DeleteDocumentResponse(BaseModel):
    success: bool
    message: str
    chunks_deleted: int


class QuestionnaireProcessRequest(BaseModel):
    product_ids: List[str]
    custom_prompt: Optional[str] = None
    # Column names are now optional - will be auto-detected
    question_column: Optional[str] = None
    answer_column: Optional[str] = None


class QuestionnaireProcessResponse(BaseModel):
    success: bool
    message: str
    output_filename: str
    questions_processed: int
    detected_columns: Optional[dict] = None




class DocumentReviewResponse(BaseModel):
    success: bool
    message: str
    output_filename: str
    statistics: dict
    changes: List[dict] = []

