import os
import tempfile
import pytest
from backend.utils.file_parser import (
    extract_text_from_file,
    extract_text_with_details,
    validate_file_upload,
    is_ocr_available,
    SUPPORTED_EXTENSIONS
)

SAMPLE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sample_resumes")

def test_validate_file_upload_valid_pdf():
    is_valid, err = validate_file_upload("resume.pdf", 1024 * 50)
    assert is_valid is True
    assert err is None

def test_validate_file_upload_valid_docx():
    is_valid, err = validate_file_upload("profile.docx", 1024 * 100)
    assert is_valid is True
    assert err is None

def test_validate_file_upload_invalid_extension():
    is_valid, err = validate_file_upload("resume.exe", 1024)
    assert is_valid is False
    assert "Unsupported file extension" in err

def test_validate_file_upload_empty_size():
    is_valid, err = validate_file_upload("empty.pdf", 0)
    assert is_valid is False
    assert "is empty (0 bytes)" in err

def test_validate_file_upload_oversized():
    is_valid, err = validate_file_upload("huge.pdf", 15 * 1024 * 1024)
    assert is_valid is False
    assert "exceeds maximum allowed size" in err

def test_extract_text_from_real_pdf():
    pdf_path = os.path.join(SAMPLE_DIR, "Rahul_Resume.pdf")
    if os.path.exists(pdf_path):
        res = extract_text_with_details(pdf_path)
        assert res["success"] is True
        assert len(res["text"]) > 100
        assert "Python" in res["text"] or "SQL" in res["text"]

def test_extract_text_from_real_docx():
    docx_path = os.path.join(SAMPLE_DIR, "Priya_Resume.docx")
    if os.path.exists(docx_path):
        res = extract_text_with_details(docx_path)
        assert res["success"] is True
        assert len(res["text"]) > 50

def test_extract_text_from_nonexistent_file():
    res = extract_text_with_details("non_existent_file.pdf")
    assert res["success"] is False
    assert "does not exist" in res["error"]

def test_extract_text_from_empty_file():
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp_name = tmp.name
    try:
        res = extract_text_with_details(tmp_name)
        assert res["success"] is False
        assert "empty" in res["error"].lower()
    finally:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)

def test_ocr_availability_function():
    avail, info = is_ocr_available()
    assert isinstance(avail, bool)
    assert isinstance(info, (str, type(None)))
