"""
Motor OCR configurable: PaddleOCR PP-OCRv4 (default) con fallback a Tesseract/Docling.

Switch via env var OCR_ENGINE=paddle|tesseract o query param ?ocr=paddle|tesseract
"""
import os
import re
import asyncio
from typing import List, Tuple


class PaddleChunk:
    """Chunk simple con page_start directo (sin metadata Docling)."""
    def __init__(self, text: str, page_start: int = 0):
        self.text = text
        self.page_start = page_start
        self.meta = None


def extract_text_paddle(pdf_path: str) -> List[dict]:
    """Extrae texto por pagina con PaddleOCR PP-OCRv4."""
    import fitz
    import numpy as np
    from PIL import Image
    from paddleocr import PaddleOCR

    use_gpu = os.getenv("PADDLE_USE_GPU", "false").lower() == "true"
    ocr = PaddleOCR(
        use_angle_cls=True,
        lang='es',
        use_gpu=use_gpu,
        show_log=False,
        ocr_version='PP-OCRv4',
    )

    doc = fitz.open(pdf_path)
    pages = []
    for page_num in range(doc.page_count):
        page = doc.load_page(page_num)
        mat = fitz.Matrix(300 / 72, 300 / 72)
        pix = page.get_pixmap(matrix=mat)
        img = np.array(Image.frombytes("RGB", [pix.width, pix.height], pix.samples))

        result = ocr.ocr(img, cls=True)
        lines = []
        if result and result[0]:
            for line in result[0]:
                text = line[1][0] if line[1] else ""
                if text.strip():
                    lines.append(text)

        pages.append({"page": page_num + 1, "text": "\n".join(lines)})
    doc.close()
    return pages


def chunk_paddle_pages(
    pages: List[dict],
    max_chunk_size: int = 800,
) -> List[PaddleChunk]:
    """Divide texto de PaddleOCR en chunks conservando page_start."""
    chunks = []
    for page_data in pages:
        text = page_data["text"].strip()
        page_num = page_data["page"]
        if not text or len(text) < 10:
            continue

        # Dividir por parrafos (doble newline o lineas vacias)
        paragraphs = re.split(r'\n\s*\n', text)
        current = ""

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            if len(current) + len(para) + 2 <= max_chunk_size:
                current = f"{current}\n\n{para}" if current else para
            else:
                if current:
                    chunks.append(PaddleChunk(current, page_num))
                if len(para) > max_chunk_size:
                    # Partir parrafo largo por oraciones o palabras
                    start = 0
                    while start < len(para):
                        end = min(start + max_chunk_size, len(para))
                        chunks.append(PaddleChunk(para[start:end], page_num))
                        start = end
                    current = ""
                else:
                    current = para

        if current:
            chunks.append(PaddleChunk(current, page_num))

    return chunks


async def run_ingestion(file_path: str, ocr_engine: str = "paddle") -> Tuple[list, str]:
    """
    Ejecuta ingestion con el motor OCR especificado.
    Returns: (chunks, engine_used)
    Si el motor pedido falla, hace fallback al otro.
    """
    if ocr_engine == "paddle":
        try:
            pages = await asyncio.to_thread(extract_text_paddle, file_path)
            chunks = chunk_paddle_pages(pages)
            if chunks:
                return chunks, "paddle"
            # PaddleOCR no produjo chunks, fallback
        except Exception as e:
            print(f"[OCR] PaddleOCR fallo: {e}. Fallback a Tesseract.")

    # Tesseract/Docling
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.datamodel.base_models import InputFormat
    from docling.chunking import HierarchicalChunker
    from docling.datamodel.pipeline_options import TesseractCliOcrOptions

    opts = PdfPipelineOptions()
    opts.do_ocr = True
    opts.ocr_options = TesseractCliOcrOptions()
    opts.do_table_structure = True
    converter = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})
    doc_result = await asyncio.to_thread(converter.convert, file_path)
    chunks = list(HierarchicalChunker().chunk(doc_result.document))
    return chunks, "tesseract"
