
import io
import re
from pathlib import Path

import pymupdf
import pytesseract

from PIL import Image
from docx import Document


# Windows configuration.
# Docker/Linux uses the default "tesseract" command from PATH.
WINDOWS_TESSERACT = Path(
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

if WINDOWS_TESSERACT.exists():
    pytesseract.pytesseract.tesseract_cmd = str(
        WINDOWS_TESSERACT
    )


def clean_text(text: str) -> str:
    """
    Clean extracted text while preserving paragraph breaks.
    """

    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    lines = []

    for line in text.split("\n"):
        line = re.sub(r"[ \t]+", " ", line)
        lines.append(line.strip())

    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def extract_pdf_text(path: Path) -> str:
    """
    Extract normal PDF text and use OCR for scanned pages.
    """

    pages = []

    with pymupdf.open(str(path)) as pdf:
        for page_number, page in enumerate(pdf, start=1):

            extracted_text = page.get_text("text") or ""

            # Use OCR when a page has little or no extractable text.
            if len(extracted_text.strip()) < 30:

                try:
                    pixmap = page.get_pixmap(
                        matrix=pymupdf.Matrix(2, 2),
                        alpha=False
                    )

                    image_bytes = pixmap.tobytes("png")

                    image = Image.open(
                        io.BytesIO(image_bytes)
                    )

                    ocr_text = pytesseract.image_to_string(
                        image,
                        lang="eng"
                    )

                    if ocr_text.strip():
                        extracted_text = ocr_text

                except Exception as exc:
                    raise RuntimeError(
                        f"OCR failed on PDF page {page_number}: {exc}"
                    ) from exc

            pages.append(extracted_text)

    return clean_text("\n\n".join(pages))


def extract_docx_text(path: Path) -> str:
    """
    Extract DOCX paragraphs and table contents.
    """

    document = Document(str(path))

    content = []

    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            content.append(paragraph.text)

    for table in document.tables:
        for row in table.rows:
            cells = [
                cell.text.strip()
                for cell in row.cells
            ]

            row_text = " | ".join(
                cell for cell in cells if cell
            )

            if row_text:
                content.append(row_text)

    return clean_text("\n".join(content))


def extract_text(file_path: str) -> str:
    """
    Extract text from PDF, scanned PDF, TXT, and DOCX documents.

    Raises an error if the file is missing, unsupported,
    or contains no extractable text.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Document not found: {file_path}"
        )

    if not path.is_file():
        raise ValueError(
            f"Document path is not a file: {file_path}"
        )

    extension = path.suffix.lower()

    if extension == ".txt":
        extracted_text = path.read_text(
            encoding="utf-8",
            errors="replace"
        )

    elif extension == ".pdf":
        extracted_text = extract_pdf_text(path)

    elif extension == ".docx":
        extracted_text = extract_docx_text(path)

    else:
        raise ValueError(
            f"Unsupported document format: {extension}"
        )

    extracted_text = clean_text(extracted_text)

    if not extracted_text:
        raise ValueError(
            "No extractable text found in the document."
        )

    return extracted_text
