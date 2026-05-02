"""
Write a Python module for parsing PDFs for a production RAG system.

Requirements:
- Use PyMuPDF (fitz)
- Extract clean text page by page
- Return structured output:
  {
    "doc_id": str,
    "pages": [
        {"page_num": int, "text": str}
    ]
  }
- Handle empty pages and noisy text
- Add basic logging
- Optimize for speed

This is part of a large-scale RAG system handling 1M+ PDFs.
"""

import fitz  # PyMuPDF
import logging
import os
import re
from typing import Dict, List

logging.basicConfig(level=logging.INFO)

def clean_text(text: str) -> str:
    """Clean the extracted text by removing extra whitespace and non-printable characters."""
    text = re.sub(r'\s+', ' ', text)  # Replace multiple whitespace with a single space
    text = re.sub(r'[^\x20-\x7E]+', '', text)  # Remove non-printable characters
    return text.strip()
def parse_pdf(file_path: str) -> Dict:
    """Parse a PDF file and return structured output."""
    logging.info(f"Parsing PDF: {file_path}")
    doc = fitz.open(file_path)
    doc_id = os.path.basename(file_path)
    pages = []
    
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        text = page.get_text()
        cleaned_text = clean_text(text)
        
        if cleaned_text:  # Only include pages with non-empty text
            pages.append(
                {
                    "page_num": page_num + 1,
                    "text": cleaned_text,
                    "metadata": {
                        "doc_id": doc_id,
                        "page_num": page_num + 1,
                    },
                }
            )
        else:
            logging.warning(f"Page {page_num + 1} is empty or contains only noise.")
    
    logging.info(f"Finished parsing PDF: {file_path} with {len(pages)} valid pages.")
    return {"doc_id": doc_id, "pages": pages}
# Example usage:
# result = parse_pdf("example.pdf")
# print(result)