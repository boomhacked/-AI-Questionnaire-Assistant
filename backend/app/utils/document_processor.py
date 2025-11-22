import os
from typing import List, Dict, Any
import PyPDF2
import pdfplumber
import pandas as pd
from docx import Document


class DocumentProcessor:
    """Process various document formats and extract text content."""
    
    @staticmethod
    def process_pdf(file_path: str) -> str:
        """Extract text from PDF file."""
        text = ""
        try:
            # Try pdfplumber first (better for complex PDFs)
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n\n"
        except Exception as e:
            # Fallback to PyPDF2
            try:
                with open(file_path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    for page in pdf_reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n\n"
            except Exception as e2:
                raise Exception(f"Failed to process PDF: {str(e)}, {str(e2)}")
        
        return text.strip()
    
    @staticmethod
    def process_csv(file_path: str) -> str:
        """Extract text from CSV file."""
        try:
            df = pd.read_csv(file_path)
            # Convert dataframe to readable text format
            text = df.to_string(index=False)
            return text
        except Exception as e:
            raise Exception(f"Failed to process CSV: {str(e)}")
    
    @staticmethod
    def process_xlsx(file_path: str) -> str:
        """Extract text from XLSX file."""
        try:
            # Read all sheets
            excel_file = pd.ExcelFile(file_path)
            text = ""
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(file_path, sheet_name=sheet_name)
                text += f"\n\n=== Sheet: {sheet_name} ===\n\n"
                text += df.to_string(index=False)
            return text.strip()
        except Exception as e:
            raise Exception(f"Failed to process XLSX: {str(e)}")
    
    @staticmethod
    def process_docx(file_path: str) -> str:
        """Extract text from Word document."""
        try:
            doc = Document(file_path)
            text = ""
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text += paragraph.text + "\n\n"
            return text.strip()
        except Exception as e:
            raise Exception(f"Failed to process Word document: {str(e)}")
    
    @staticmethod
    def process_document(file_path: str) -> str:
        """Process document based on file extension."""
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()
        
        if ext == '.pdf':
            return DocumentProcessor.process_pdf(file_path)
        elif ext == '.csv':
            return DocumentProcessor.process_csv(file_path)
        elif ext in ['.xlsx', '.xls']:
            return DocumentProcessor.process_xlsx(file_path)
        elif ext in ['.docx', '.doc']:
            return DocumentProcessor.process_docx(file_path)
        else:
            raise ValueError(f"Unsupported file format: {ext}")
    
    @staticmethod
    def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """Split text into overlapping chunks."""
        if not text:
            return []
        
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            end = start + chunk_size
            
            # If not the last chunk, try to break at sentence or word boundary
            if end < text_length:
                # Look for sentence boundary (., !, ?)
                for i in range(end, max(start + chunk_size - 200, start), -1):
                    if text[i] in '.!?\n':
                        end = i + 1
                        break
                else:
                    # Look for word boundary
                    for i in range(end, max(start + chunk_size - 100, start), -1):
                        if text[i].isspace():
                            end = i
                            break
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Move start position with overlap
            start = end - overlap if end < text_length else text_length
        
        return chunks

