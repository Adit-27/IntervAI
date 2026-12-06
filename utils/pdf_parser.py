"""
pdf_parser.py
Handles resume PDF upload, text extraction, and basic cleaning for IntervAI.
"""

import re
from pypdf import PdfReader


class ResumeParsingError(Exception):
    """Raised when a resume PDF cannot be parsed into usable text."""
    pass


def extract_text_from_pdf(uploaded_file) -> str:
    """
    Extract raw text from an uploaded PDF file-like object (e.g. Streamlit's
    UploadedFile) using pypdf.

    Raises ResumeParsingError on empty, corrupted, or unreadable PDFs.
    """
    try:
        reader = PdfReader(uploaded_file)
    except Exception as exc:
        raise ResumeParsingError(f"Could not open the PDF file: {exc}")

    if len(reader.pages) == 0:
        raise ResumeParsingError("The uploaded PDF has no pages.")

    raw_text = []
    for page in reader.pages:
        try:
            page_text = page.extract_text() or ""
        except Exception:
            page_text = ""
        raw_text.append(page_text)

    full_text = "\n".join(raw_text).strip()

    if not full_text:
        raise ResumeParsingError(
            "No extractable text was found in this PDF. "
            "It may be a scanned/image-based resume — please upload a text-based PDF."
        )

    return full_text


def clean_resume_text(raw_text: str, max_chars: int = 6000) -> str:
    """
    Clean extracted resume text: collapse whitespace, strip odd characters,
    and truncate very long resumes so prompts stay within a reasonable size.
    """
    text = re.sub(r"[ \t]+", " ", raw_text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()

    if len(text) > max_chars:
        text = text[:max_chars] + "\n...[resume truncated for length]"

    return text


def process_resume(uploaded_file) -> str:
    """Convenience wrapper: extract + clean in one call."""
    raw = extract_text_from_pdf(uploaded_file)
    return clean_resume_text(raw)
