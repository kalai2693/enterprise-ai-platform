
from pathlib import Path

import pytest

from src.services.document_processor import extract_text


FIXTURES = Path(__file__).parent / "fixtures" / "document_processor"


def test_extract_txt(tmp_path):
    file_path = tmp_path / "sample.txt"
    file_path.write_text(
        "Employee: John\nDepartment: IT",
        encoding="utf-8",
    )

    result = extract_text(str(file_path))

    assert "Employee: John" in result
    assert "Department: IT" in result


def test_extract_normal_pdf():
    file_path = FIXTURES / "normal_test.pdf"

    result = extract_text(str(file_path))

    assert "Normal PDF Test" in result
    assert "Employee: John" in result
    assert "Database Administrator" in result


def test_extract_scanned_pdf_with_ocr():
    file_path = FIXTURES / "scanned_test.pdf"

    result = extract_text(str(file_path))

    assert "Employee: John" in result
    assert "Database Administrator" in result


def test_extract_docx_paragraphs_and_tables():
    file_path = FIXTURES / "docx_test.docx"

    result = extract_text(str(file_path))

    assert "DOCX Extraction Test" in result
    assert "Employee: John" in result
    assert "Department: IT" in result
    assert "Oracle DBA" in result
    assert "3 years" in result


def test_missing_document():
    with pytest.raises(FileNotFoundError):
        extract_text("missing_document.txt")


def test_unsupported_document(tmp_path):
    file_path = tmp_path / "sample.xlsx"
    file_path.write_text("Unsupported format", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported document format"):
        extract_text(str(file_path))


def test_empty_txt_document(tmp_path):
    file_path = tmp_path / "empty.txt"
    file_path.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="No extractable text"):
        extract_text(str(file_path))
