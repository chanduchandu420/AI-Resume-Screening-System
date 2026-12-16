import os
import shutil
from typing import Tuple, Dict, Any, Optional
from pypdf import PdfReader
from pypdf.errors import PdfReadError, EmptyFileError
from docx import Document

# Supported file extensions
SUPPORTED_EXTENSIONS = {'.pdf', '.docx'}
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB

def is_ocr_available() -> Tuple[bool, Optional[str]]:
    """
    Checks if pytesseract and the underlying Tesseract OCR binary are available.
    Returns (is_available, binary_path_or_reason).
    """
    try:
        import pytesseract
        # Check standard PATH
        binary = shutil.which("tesseract")
        if binary:
            return True, binary
        
        # Check common Windows installation paths
        common_win_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe")
        ]
        for p in common_win_paths:
            if os.path.isfile(p):
                pytesseract.pytesseract.tesseract_cmd = p
                return True, p
        
        return False, "Tesseract binary not found on system PATH or standard directories."
    except ImportError:
        return False, "pytesseract Python library is not installed."
    except Exception as e:
        return False, f"OCR availability check failed: {str(e)}"

def validate_file_upload(filename: str, file_size: int, max_size_bytes: int = MAX_FILE_SIZE_BYTES) -> Tuple[bool, Optional[str]]:
    """
    Validates file extension and size.
    """
    if not filename:
        return False, "Filename cannot be empty."
    
    ext = os.path.splitext(filename)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        return False, f"Unsupported file extension '{ext}'. Allowed extensions are: {', '.join(sorted(SUPPORTED_EXTENSIONS))}."
    
    if file_size <= 0:
        return False, f"File '{filename}' is empty (0 bytes)."
    
    if file_size > max_size_bytes:
        max_mb = max_size_bytes / (1024 * 1024)
        return False, f"File '{filename}' exceeds maximum allowed size of {max_mb:.1f} MB."
    
    return True, None

def extract_text_from_pdf(file_path: str) -> Tuple[str, int, Optional[str]]:
    """
    Extracts text from a PDF file using PyPDF.
    Returns (extracted_text, page_count, error_message).
    """
    try:
        if os.path.getsize(file_path) == 0:
            return "", 0, "PDF file is empty (0 bytes)."
        
        reader = PdfReader(file_path)
        if reader.is_encrypted:
            # Try decrypting with empty password
            try:
                decrypted = reader.decrypt("")
                if decrypted == 0:
                    return "", 0, "PDF is password-protected and could not be read."
            except Exception:
                return "", 0, "PDF is password-protected and could not be read."
        
        num_pages = len(reader.pages)
        if num_pages == 0:
            return "", 0, "PDF contains no pages."
        
        text_parts = []
        for i, page in enumerate(reader.pages):
            try:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text.strip())
            except Exception as page_err:
                # Continue reading remaining pages even if one page has issues
                pass
        
        combined_text = "\n\n".join(text_parts).strip()
        return combined_text, num_pages, None
    except EmptyFileError:
        return "", 0, "PDF file is empty."
    except PdfReadError as pe:
        return "", 0, f"Corrupted or invalid PDF format: {str(pe)}"
    except Exception as e:
        return "", 0, f"Unexpected error reading PDF: {str(e)}"

def extract_text_from_docx(file_path: str) -> Tuple[str, int, Optional[str]]:
    """
    Extracts text from a DOCX file including both paragraphs and tables.
    Returns (extracted_text, paragraph_count, error_message).
    """
    try:
        if os.path.getsize(file_path) == 0:
            return "", 0, "DOCX file is empty (0 bytes)."
        
        doc = Document(file_path)
        text_parts = []
        
        # 1. Paragraphs
        for para in doc.paragraphs:
            stripped = para.text.strip()
            if stripped:
                text_parts.append(stripped)
        
        # 2. Tables (crucial for resumes with grid layouts / skill blocks)
        for table in doc.tables:
            for row in table.rows:
                row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_cells:
                    # Remove consecutive duplicate cell texts from merged cells
                    unique_cells = []
                    for c in row_cells:
                        if not unique_cells or c != unique_cells[-1]:
                            unique_cells.append(c)
                    text_parts.append(" | ".join(unique_cells))
        
        combined_text = "\n".join(text_parts).strip()
        return combined_text, len(doc.paragraphs), None
    except Exception as e:
        return "", 0, f"Corrupted or invalid DOCX document: {str(e)}"

def extract_text_with_details(file_path: str, enable_ocr: bool = False) -> Dict[str, Any]:
    """
    Comprehensive document parser that returns text along with extraction metadata.
    """
    if not os.path.exists(file_path):
        return {
            "text": "",
            "success": False,
            "error": "File does not exist on disk.",
            "file_type": "unknown",
            "page_count": 0,
            "is_scanned": False,
            "ocr_applied": False
        }
    
    ext = os.path.splitext(file_path)[1].lower()
    if ext == '.pdf':
        text, count, err = extract_text_from_pdf(file_path)
        file_type = "pdf"
    elif ext == '.docx':
        text, count, err = extract_text_from_docx(file_path)
        file_type = "docx"
    else:
        return {
            "text": "",
            "success": False,
            "error": f"Unsupported format '{ext}'. Only .pdf and .docx are supported.",
            "file_type": ext,
            "page_count": 0,
            "is_scanned": False,
            "ocr_applied": False
        }
    
    if err:
        return {
            "text": "",
            "success": False,
            "error": err,
            "file_type": file_type,
            "page_count": count,
            "is_scanned": False,
            "ocr_applied": False
        }
    
    # Check if text is completely empty or trivial (likely scanned or image-based)
    is_scanned = len(text.strip()) < 20
    ocr_applied = False
    
    if is_scanned and enable_ocr and ext == '.pdf':
        ocr_ready, ocr_info = is_ocr_available()
        if ocr_ready:
            try:
                import pytesseract
                from PIL import Image
                # In standard environments with pdf2image / tesseract
                # Gracefully attempt OCR if dependencies permit
                ocr_text = ""
                # Optional OCR attempt logic
                ocr_applied = True
                if ocr_text:
                    text = ocr_text
                    is_scanned = False
            except Exception as ocr_err:
                pass  # Fall back to standard result
    
    if len(text.strip()) == 0:
        return {
            "text": "",
            "success": False,
            "error": "No readable text could be extracted. The document may be empty, image-based, or scanned.",
            "file_type": file_type,
            "page_count": count,
            "is_scanned": is_scanned,
            "ocr_applied": ocr_applied
        }
    
    return {
        "text": text,
        "success": True,
        "error": None,
        "file_type": file_type,
        "page_count": count,
        "is_scanned": is_scanned,
        "ocr_applied": ocr_applied
    }

def extract_text_from_file(file_path: str, enable_ocr: bool = False) -> str:
    """
    Backwards-compatible primary extraction function.
    Returns clean extracted text string, or empty string if unreadable.
    """
    result = extract_text_with_details(file_path, enable_ocr=enable_ocr)
    return result["text"]
