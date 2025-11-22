import os
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from docx import Document
from app.config import settings
from app.services.vector_store import vector_store
from app.services.llm_service import llm_service


class QuestionnaireProcessor:
    """Process questionnaire files and generate answers."""
    
    @staticmethod
    def detect_question_columns(df: pd.DataFrame) -> Tuple[Optional[str], Optional[str]]:
        """
        Intelligently detect question and answer columns.
        Returns: (question_column, answer_column)
        """
        # Common question column keywords
        question_keywords = [
            'question', 'query', 'q', 'questions', 'item', 'requirement',
            'control', 'criteria', 'description', 'request', 'inquiry'
        ]
        
        # Common answer column keywords
        answer_keywords = [
            'answer', 'response', 'a', 'answers', 'reply', 'solution',
            'result', 'status', 'compliance', 'implementation'
        ]
        
        question_col = None
        answer_col = None
        
        # Check column names (case-insensitive)
        for col in df.columns:
            col_lower = str(col).lower().strip()
            
            # Check for question column
            if not question_col:
                for keyword in question_keywords:
                    if keyword in col_lower:
                        question_col = col
                        break
            
            # Check for answer column
            if not answer_col:
                for keyword in answer_keywords:
                    if keyword in col_lower:
                        answer_col = col
                        break
        
        # If not found by keywords, use heuristics
        if not question_col:
            # Find column with longest average text length (likely questions)
            max_avg_len = 0
            for col in df.columns:
                if df[col].dtype == 'object':  # Text column
                    avg_len = df[col].astype(str).str.len().mean()
                    if avg_len > max_avg_len:
                        max_avg_len = avg_len
                        question_col = col
        
        # If answer column not found, look for empty or mostly empty column
        if not answer_col:
            for col in df.columns:
                if col != question_col:
                    empty_ratio = df[col].isna().sum() / len(df)
                    if empty_ratio > 0.5:  # More than 50% empty
                        answer_col = col
                        break
        
        return question_col, answer_col
    
    @staticmethod
    def _process_word_questionnaire(file_path: str) -> pd.DataFrame:
        """Extract questionnaire data from Word document."""
        doc = Document(file_path)
        
        # Try to extract tables first (most common format for questionnaires)
        if doc.tables:
            # Use the first table found
            table = doc.tables[0]
            data = []
            headers = None
            
            for i, row in enumerate(table.rows):
                row_data = [cell.text.strip() for cell in row.cells]
                if i == 0:
                    # First row is likely headers
                    headers = row_data
                else:
                    data.append(row_data)
            
            if headers and data:
                df = pd.DataFrame(data, columns=headers)
                return df
        
        # If no tables, extract paragraphs as questions
        questions = []
        for para in doc.paragraphs:
            text = para.text.strip()
            if text and len(text) > 10:  # Filter out very short lines
                questions.append(text)
        
        if questions:
            df = pd.DataFrame({
                'Question': questions,
                'Answer': [''] * len(questions)
            })
            return df
        
        raise ValueError("No questionnaire data found in Word document. Document should contain either a table or a list of questions.")
    
    @staticmethod
    def process_questionnaire(
        file_path: str,
        product_ids: List[str],
        question_column: Optional[str] = None,
        answer_column: Optional[str] = None,
        custom_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """Process a questionnaire file and fill in answers with optional custom prompt."""
        # Determine file type
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()
        
        # Read the file
        if ext == '.csv':
            df = pd.read_csv(file_path)
        elif ext in ['.xlsx', '.xls']:
            df = pd.read_excel(file_path)
        elif ext in ['.docx', '.doc']:
            # Process Word document - extract tables or paragraphs as questions
            df = QuestionnaireProcessor._process_word_questionnaire(file_path)
        else:
            raise ValueError(f"Unsupported file format: {ext}")
        
        # Auto-detect columns if not provided
        detected_question_col = None
        detected_answer_col = None
        
        if not question_column or not answer_column:
            detected_question_col, detected_answer_col = QuestionnaireProcessor.detect_question_columns(df)
        
        # Use detected or provided columns
        question_column = question_column or detected_question_col
        answer_column = answer_column or detected_answer_col
        
        if not question_column:
            raise ValueError("Could not detect question column. Please specify it manually.")
        
        # Validate question column exists
        if question_column not in df.columns:
            raise ValueError(f"Question column '{question_column}' not found in file")
        
        # Create answer column if it doesn't exist
        if not answer_column:
            answer_column = "Answer"
        
        if answer_column not in df.columns:
            df[answer_column] = ""
        
        # Build system prompt with custom instructions
        system_prompt_addition = ""
        if custom_prompt:
            system_prompt_addition = f"\n\nAdditional Instructions: {custom_prompt}"
        
        # Process each question
        questions_processed = 0
        for idx, row in df.iterrows():
            question = row[question_column]
            
            # Skip empty questions
            if pd.isna(question) or str(question).strip() == "":
                continue
            
            try:
                # Search for relevant context
                context_chunks = vector_store.search(
                    product_ids=product_ids,
                    query=str(question),
                    top_k=settings.TOP_K_RESULTS
                )
                
                # Generate answer with custom prompt if provided
                if context_chunks:
                    result = llm_service.answer_question(
                        question=str(question),
                        context_chunks=context_chunks,
                        custom_prompt=custom_prompt
                    )
                    answer = result['answer']
                else:
                    answer = "No relevant information found in the knowledge base."
                
                # Update dataframe
                df.at[idx, answer_column] = answer
                questions_processed += 1
                
            except Exception as e:
                df.at[idx, answer_column] = f"Error: {str(e)}"
        
        # Generate output filename
        base_name = os.path.splitext(os.path.basename(file_path))[0]
        output_filename = f"{base_name}_answered{ext}"
        output_path = os.path.join(settings.OUTPUT_DIR, output_filename)
        
        # Ensure output directory exists
        os.makedirs(settings.OUTPUT_DIR, exist_ok=True)
        
        # Save the file
        if ext == '.csv':
            df.to_csv(output_path, index=False)
        elif ext in ['.docx', '.doc']:
            # Save as Excel for Word input (easier to read)
            output_filename = f"{base_name}_answered.xlsx"
            output_path = os.path.join(settings.OUTPUT_DIR, output_filename)
            df.to_excel(output_path, index=False)
        else:
            df.to_excel(output_path, index=False)
        
        return {
            'success': True,
            'output_path': output_path,
            'output_filename': output_filename,
            'questions_processed': questions_processed,
            'detected_columns': {
                'question_column': question_column,
                'answer_column': answer_column
            } if detected_question_col or detected_answer_col else None
        }


# Global instance
questionnaire_processor = QuestionnaireProcessor()

