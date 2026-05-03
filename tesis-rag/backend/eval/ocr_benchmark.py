#!/usr/bin/env python3
"""
Benchmark de OCR: compara calidad de extraccion entre Tesseract (actual)
y alternativas disponibles en el entorno.

Uso:
    cd backend
    python eval/ocr_benchmark.py [--pdf path/to/file.pdf]

Mide:
    - Caracteres extraidos
    - Chunks producidos por Docling
    - Calidad percibida (heuristicas: % whitespace, largo promedio de chunk, deteccion de estructura)
    - Tiempo de procesamiento

NO cambia el OCR por defecto del pipeline.
"""
import os
import sys
import time
import json
import argparse
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))

DEFAULT_PDFS = [
    os.path.join(REPO_ROOT, "pagare_muestra.pdf"),
    os.path.join(REPO_ROOT, "pdf (1).pdf"),
    os.path.join(REPO_ROOT, "pdf.pdf"),
]


def run_docling_tesseract(pdf_path: str) -> dict:
    """Extraccion con Docling + Tesseract (pipeline actual)."""
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.datamodel.base_models import InputFormat
    from docling.chunking import HierarchicalChunker
    from docling.datamodel.pipeline_options import TesseractCliOcrOptions

    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_ocr = True
    pipeline_options.ocr_options = TesseractCliOcrOptions()
    pipeline_options.do_table_structure = True
    converter = DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)}
    )

    t0 = time.time()
    doc_result = converter.convert(pdf_path)
    convert_time = time.time() - t0

    markdown = doc_result.document.export_to_markdown()

    t0 = time.time()
    chunks = list(HierarchicalChunker().chunk(doc_result.document))
    chunk_time = time.time() - t0

    chunk_texts = [c.text for c in chunks]
    avg_chunk_len = sum(len(t) for t in chunk_texts) / max(len(chunk_texts), 1)

    # Heuristicas de calidad
    total_chars = len(markdown)
    whitespace_ratio = markdown.count(' ') / max(total_chars, 1)
    # Detectar "basura OCR": lineas muy cortas o con muchos caracteres raros
    lines = markdown.split('\n')
    short_lines = sum(1 for l in lines if 0 < len(l.strip()) < 5)
    short_line_ratio = short_lines / max(len(lines), 1)

    # Detectar estructura (headings markdown)
    heading_count = sum(1 for l in lines if l.strip().startswith('#'))

    return {
        "ocr_engine": "Tesseract (TesseractCliOcrOptions)",
        "convert_time_s": round(convert_time, 1),
        "chunk_time_s": round(chunk_time, 1),
        "total_chars": total_chars,
        "total_chunks": len(chunks),
        "avg_chunk_len": round(avg_chunk_len, 0),
        "whitespace_ratio": round(whitespace_ratio, 3),
        "short_line_ratio": round(short_line_ratio, 3),
        "heading_count": heading_count,
        "markdown_preview": markdown[:500],
    }


def run_docling_no_ocr(pdf_path: str) -> dict:
    """Extraccion con Docling SIN OCR (solo texto digital nativo)."""
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.datamodel.base_models import InputFormat
    from docling.chunking import HierarchicalChunker

    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_ocr = False
    pipeline_options.do_table_structure = True
    converter = DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)}
    )

    t0 = time.time()
    doc_result = converter.convert(pdf_path)
    convert_time = time.time() - t0

    markdown = doc_result.document.export_to_markdown()
    t0 = time.time()
    chunks = list(HierarchicalChunker().chunk(doc_result.document))
    chunk_time = time.time() - t0

    chunk_texts = [c.text for c in chunks]
    avg_chunk_len = sum(len(t) for t in chunk_texts) / max(len(chunk_texts), 1)
    total_chars = len(markdown)
    lines = markdown.split('\n')
    heading_count = sum(1 for l in lines if l.strip().startswith('#'))

    return {
        "ocr_engine": "Sin OCR (solo texto nativo)",
        "convert_time_s": round(convert_time, 1),
        "chunk_time_s": round(chunk_time, 1),
        "total_chars": total_chars,
        "total_chunks": len(chunks),
        "avg_chunk_len": round(avg_chunk_len, 0),
        "whitespace_ratio": round(markdown.count(' ') / max(total_chars, 1), 3),
        "short_line_ratio": 0,
        "heading_count": heading_count,
        "markdown_preview": markdown[:500],
    }


def print_benchmark(results: list):
    print("\n" + "=" * 90)
    print("BENCHMARK OCR")
    print(f"Fecha: {datetime.now().isoformat()}")
    print("=" * 90)

    for file_result in results:
        print(f"\n{'='*70}")
        print(f"Archivo: {file_result['filename']}")
        print(f"{'='*70}")

        for r in file_result["engines"]:
            print(f"\n  Engine: {r['ocr_engine']}")
            print(f"    Tiempo conversion: {r['convert_time_s']}s")
            print(f"    Caracteres:        {r['total_chars']}")
            print(f"    Chunks:            {r['total_chunks']}")
            print(f"    Avg chunk len:     {r['avg_chunk_len']}")
            print(f"    Whitespace ratio:  {r['whitespace_ratio']}")
            print(f"    Short line ratio:  {r['short_line_ratio']}")
            print(f"    Headings detectados: {r['heading_count']}")

        # Comparacion
        engines = file_result["engines"]
        if len(engines) >= 2:
            t = engines[0]  # Tesseract
            n = engines[1]  # No-OCR
            char_diff = t["total_chars"] - n["total_chars"]
            chunk_diff = t["total_chunks"] - n["total_chunks"]
            print(f"\n  COMPARACION:")
            print(f"    Caracteres extra con OCR: {char_diff:+d} ({char_diff/max(n['total_chars'],1)*100:+.0f}%)")
            print(f"    Chunks extra con OCR:     {chunk_diff:+d}")
            if n["total_chars"] < 100 and t["total_chars"] > 1000:
                print(f"    >> ESTE PDF ES ESCANEADO. OCR es esencial.")
            elif abs(char_diff) < 500:
                print(f"    >> PDF digital. OCR aporta poco.")
            else:
                print(f"    >> PDF mixto. OCR mejora extraccion.")

    print("\n" + "=" * 90)
    print("CONCLUSION")
    print("  Tesseract es el OCR actual. Para evaluar alternativas (docTR, PaddleOCR, EasyOCR),")
    print("  instalar la libreria y agregar una funcion run_docling_<alt>() en este script.")
    print("  El harness esta listo para comparar multiples engines.")
    print("=" * 90)


def main():
    parser = argparse.ArgumentParser(description="OCR Benchmark")
    parser.add_argument("--pdf", nargs="*", help="PDFs a evaluar (default: 3 del repo)")
    args = parser.parse_args()

    pdfs = args.pdf if args.pdf else [p for p in DEFAULT_PDFS if os.path.exists(p)]
    if not pdfs:
        print("No se encontraron PDFs para evaluar")
        sys.exit(1)

    print(f"Evaluando {len(pdfs)} PDFs...")
    results = []

    for pdf_path in pdfs:
        fname = os.path.basename(pdf_path)
        print(f"\n--- {fname} ---")
        engines = []

        print(f"  Corriendo Tesseract OCR...")
        try:
            r1 = run_docling_tesseract(pdf_path)
            engines.append(r1)
            print(f"    -> {r1['total_chunks']} chunks, {r1['total_chars']} chars, {r1['convert_time_s']}s")
        except Exception as e:
            print(f"    ERROR: {e}")

        print(f"  Corriendo sin OCR (texto nativo)...")
        try:
            r2 = run_docling_no_ocr(pdf_path)
            engines.append(r2)
            print(f"    -> {r2['total_chunks']} chunks, {r2['total_chars']} chars, {r2['convert_time_s']}s")
        except Exception as e:
            print(f"    ERROR: {e}")

        results.append({"filename": fname, "engines": engines})

    print_benchmark(results)

    out_path = os.path.join(SCRIPT_DIR, f"ocr_benchmark_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False, default=str)
    print(f"\nBenchmark guardado: {out_path}")


if __name__ == "__main__":
    main()
