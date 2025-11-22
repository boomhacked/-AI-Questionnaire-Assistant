import os
import shutil
import uuid
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import List, Dict, Any
from app.models import ProductInfo, UploadResponse, DeleteDocumentResponse, DocumentInfo
from app.services.vector_store import vector_store
from app.utils.document_processor import DocumentProcessor
from app.config import settings

router = APIRouter(prefix="/api/knowledge-base", tags=["knowledge-base"])


@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    product_name: str = Form(...)
):
    """Upload and process a knowledge base document for a product."""
    try:
        # Generate product_id from product_name
        product_id = product_name.lower().replace(' ', '-').replace('_', '-')
        product_id = ''.join(c for c in product_id if c.isalnum() or c == '-')
        
        # Validate file type
        allowed_extensions = ['.pdf', '.csv', '.xlsx', '.xls', '.docx', '.doc']
        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
            )
        
        # Ensure upload directory exists
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        
        # Generate unique document ID
        document_id = str(uuid.uuid4())
        
        # Save uploaded file with document ID
        safe_filename = f"{document_id}_{file.filename}"
        file_path = os.path.join(settings.UPLOAD_DIR, safe_filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Process document
        text = DocumentProcessor.process_document(file_path)
        
        # Chunk the text
        chunks = DocumentProcessor.chunk_text(
            text,
            chunk_size=settings.CHUNK_SIZE,
            overlap=settings.CHUNK_OVERLAP
        )
        
        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No text content could be extracted from the document"
            )
        
        # Create product collection if it doesn't exist
        vector_store.create_product_collection(product_id, product_name)
        
        # Add chunks to vector store with document tracking
        chunks_created = vector_store.add_documents(
            product_id=product_id,
            document_id=document_id,
            filename=file.filename,
            chunks=chunks
        )
        
        return UploadResponse(
            success=True,
            message=f"Successfully processed {file.filename}",
            product_id=product_id,
            product_name=product_name,
            document_id=document_id,
            filename=file.filename,
            chunks_created=chunks_created
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload-bulk", response_model=Dict[str, Any])
async def upload_documents_bulk(
    files: List[UploadFile] = File(...),
    product_name: str = Form(...)
):
    """Upload and process multiple knowledge base documents for a product."""
    results = []
    errors = []
    
    try:
        # Generate product_id from product_name
        product_id = product_name.lower().replace(' ', '-').replace('_', '-')
        product_id = ''.join(c for c in product_id if c.isalnum() or c == '-')
        
        # Validate file types
        allowed_extensions = ['.pdf', '.csv', '.xlsx', '.xls', '.docx', '.doc']
        
        # Create product collection if it doesn't exist
        vector_store.create_product_collection(product_id, product_name)
        
        # Ensure upload directory exists
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        
        # Process each file
        for file in files:
            try:
                file_ext = os.path.splitext(file.filename)[1].lower()
                if file_ext not in allowed_extensions:
                    errors.append({
                        "filename": file.filename,
                        "error": f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
                    })
                    continue
                
                # Generate unique document ID
                document_id = str(uuid.uuid4())
                
                # Save uploaded file with document ID
                safe_filename = f"{document_id}_{file.filename}"
                file_path = os.path.join(settings.UPLOAD_DIR, safe_filename)
                with open(file_path, "wb") as buffer:
                    shutil.copyfileobj(file.file, buffer)
                
                # Process document
                text = DocumentProcessor.process_document(file_path)
                
                # Chunk the text
                chunks = DocumentProcessor.chunk_text(
                    text,
                    chunk_size=settings.CHUNK_SIZE,
                    overlap=settings.CHUNK_OVERLAP
                )
                
                if not chunks:
                    errors.append({
                        "filename": file.filename,
                        "error": "No text content could be extracted from the document"
                    })
                    continue
                
                # Add chunks to vector store with document tracking
                chunks_created = vector_store.add_documents(
                    product_id=product_id,
                    document_id=document_id,
                    filename=file.filename,
                    chunks=chunks
                )
                
                results.append({
                    "filename": file.filename,
                    "document_id": document_id,
                    "chunks_created": chunks_created,
                    "success": True
                })
                
            except Exception as e:
                errors.append({
                    "filename": file.filename,
                    "error": str(e)
                })
        
        return {
            "success": len(results) > 0,
            "message": f"Processed {len(results)} of {len(files)} files successfully",
            "product_id": product_id,
            "product_name": product_name,
            "results": results,
            "errors": errors,
            "total_files": len(files),
            "successful_files": len(results),
            "failed_files": len(errors)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/products", response_model=List[ProductInfo])
async def list_products():
    """List all products in the knowledge base."""
    try:
        products = vector_store.list_products()
        
        # Convert to ProductInfo models
        product_infos = []
        for product in products:
            documents = [
                DocumentInfo(**doc) for doc in product.get('documents', [])
            ]
            
            product_infos.append(ProductInfo(
                product_id=product['product_id'],
                product_name=product['product_name'],
                document_count=product.get('document_count', 0),
                total_chunks=product['total_chunks'],
                documents=documents
            ))
        
        return product_infos
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/products/{product_id}")
async def delete_product(product_id: str):
    """Delete a product and its knowledge base."""
    try:
        success = vector_store.delete_product(product_id)
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Product {product_id} not found"
            )
        
        return {"success": True, "message": f"Product {product_id} deleted"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/products/{product_id}", response_model=ProductInfo)
async def get_product_info(product_id: str):
    """Get information about a specific product."""
    try:
        info = vector_store.get_product_info(product_id)
        
        if not info:
            raise HTTPException(
                status_code=404,
                detail=f"Product {product_id} not found"
            )
        
        documents = [
            DocumentInfo(**doc) for doc in info.get('documents', [])
        ]
        
        return ProductInfo(
            product_id=info['product_id'],
            product_name=info['product_name'],
            document_count=info.get('document_count', 0),
            total_chunks=info['total_chunks'],
            documents=documents
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/products/{product_id}/documents/{document_id}", response_model=DeleteDocumentResponse)
async def delete_document(product_id: str, document_id: str):
    """Delete a specific document from a product's knowledge base."""
    try:
        chunks_deleted = vector_store.delete_document(product_id, document_id)
        
        if chunks_deleted == 0:
            raise HTTPException(
                status_code=404,
                detail=f"Document {document_id} not found in product {product_id}"
            )
        
        return DeleteDocumentResponse(
            success=True,
            message=f"Document deleted successfully",
            chunks_deleted=chunks_deleted
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/products/{product_id}/documents", response_model=List[DocumentInfo])
async def list_documents(product_id: str):
    """List all documents for a specific product."""
    try:
        documents = vector_store.get_documents(product_id)
        return [DocumentInfo(**doc) for doc in documents]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

