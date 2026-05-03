#!/usr/bin/env python3
"""
OCR Benchmark dentro de Docker con GPU.
Compara: Tesseract (Docling) vs PaddleOCR PP-OCRv4 vs GOT-OCR2.0

Uso:
    docker run --gpus '"device=1"' -v $(pwd)/backend/eval:/output ocr-bench
    docker run --gpus '"device=1"' -v $(pwd)/backend/eval:/output ocr-bench python3 ocr_benchmark_docker.py --skip-got
"""
import os
import sys
import json
import time
import glob
import re
import traceback
import argparse
from datetime import datetime

PDF_DIR = "/benchmark/pdfs"
OUTPUT_DIR = "/output"


def _metrics(engine_name, convert_time, full_text, chunk_texts):
    total_chars = len(full_text)
    total_chunks = len(chunk_texts)
    avg_chunk_len = sum(len(t) for t in chunk_texts) / max(total_chunks, 1)
    lines = full_text.split('\n')
    non_empty = [l for l in lines if l.strip()]
    short = sum(1 for l in non_empty if len(l.strip()) < 5)
    alpha = len(re.findall(r'[a-záéíóúñüA-ZÁÉÍÓÚÑÜ]', full_text))
    return {
        "engine": engine_name,
        "convert_time_s": round(convert_time, 1),
        "total_chars": total_chars,
        "total_chunks": total_chunks,
        "avg_chunk_len": round(avg_chunk_len, 0),
        "short_line_ratio": round(short / max(len(non_empty), 1), 3),
        "alpha_ratio": round(alpha / max(total_chars, 1), 3),
        "preview": full_text[:300],
    }


def run_tesseract(pdf_path):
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
    t0 = time.time()
    result = converter.convert(pdf_path)
    elapsed = time.time() - t0
    md = result.document.export_to_markdown()
    chunks = [c.text for c in HierarchicalChunker().chunk(result.document)]
    return _metrics("Tesseract (Docling)", elapsed, md, chunks)


def run_paddleocr(pdf_path):
    import fitz
    from paddleocr import PaddleOCR
    import numpy as np
    from PIL import Image

    ocr = PaddleOCR(use_angle_cls=True, lang='es', use_gpu=True, show_log=False, ocr_version='PP-OCRv4')
    doc = fitz.open(pdf_path)
    parts = []
    page_texts = []
    t0 = time.time()
    for pn in range(doc.page_count):
        page = doc.load_page(pn)
        mat = fitz.Matrix(300/72, 300/72)
        pix = page.get_pixmap(matrix=mat)
        img = np.array(Image.frombytes("RGB", [pix.width, pix.height], pix.samples))
        result = ocr.ocr(img, cls=True)
        lines = []
        if result and result[0]:
            for line in result[0]:
                lines.append(line[1][0] if line[1] else "")
        pt = "\n".join(lines)
        page_texts.append(pt)
        parts.append(f"--- Pagina {pn+1} ---\n{pt}")
    elapsed = time.time() - t0
    doc.close()
    full = "\n\n".join(parts)
    chunks = [t for t in page_texts if len(t.strip()) > 20]
    return _metrics("PaddleOCR PP-OCRv4 (GPU)", elapsed, full, chunks)


def run_got_ocr(pdf_path):
    import fitz
    import torch
    from transformers import AutoModel, AutoTokenizer

    model_name = "stepfun-ai/GOT-OCR-2.0-hf"
    print(f"    Cargando {model_name}...")
    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    model = AutoModel.from_pretrained(model_name, trust_remote_code=True, torch_dtype=torch.float16, device_map="auto", low_cpu_mem_usage=True)
    model.eval()

    doc = fitz.open(pdf_path)
    parts = []
    page_texts = []
    tmp = "/tmp/got_pages"
    os.makedirs(tmp, exist_ok=True)
    t0 = time.time()
    for pn in range(doc.page_count):
        page = doc.load_page(pn)
        pix = page.get_pixmap(matrix=fitz.Matrix(300/72, 300/72))
        img_path = f"{tmp}/p{pn}.png"
        pix.save(img_path)
        try:
            pt = model.chat(tokenizer, img_path, ocr_type='ocr')
            pt = pt if isinstance(pt, str) else str(pt)
        except Exception as e:
            pt = f"[ERROR p{pn+1}: {str(e)[:80]}]"
        page_texts.append(pt)
        parts.append(f"--- Pagina {pn+1} ---\n{pt}")
    elapsed = time.time() - t0
    doc.close()
    for f in glob.glob(f"{tmp}/*.png"):
        os.remove(f)
    full = "\n\n".join(parts)
    chunks = [t for t in page_texts if len(t.strip()) > 20]
    del model, tokenizer
    torch.cuda.empty_cache()
    return _metrics("GOT-OCR 2.0 (GPU)", elapsed, full, chunks)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-got", action="store_true", help="Skip GOT-OCR2 (slow model download)")
    args = parser.parse_args()

    pdfs = sorted(glob.glob(os.path.join(PDF_DIR, "*.pdf")))
    if not pdfs:
        print("No PDFs found"); sys.exit(1)

    engines = [("Tesseract", run_tesseract), ("PaddleOCR", run_paddleocr)]
    if not args.skip_got:
        engines.append(("GOT-OCR2", run_got_ocr))

    print(f"{'='*90}\nOCR BENCHMARK — {datetime.now().isoformat()}\nPDFs: {len(pdfs)} | Engines: {', '.join(e[0] for e in engines)}\n{'='*90}")

    all_results = []
    for pdf_path in pdfs:
        fname = os.path.basename(pdf_path)
        print(f"\n--- {fname} ---")
        fr = {"filename": fname, "engines": []}
        for ename, efn in engines:
            print(f"  [{ename}]...", end=" ", flush=True)
            try:
                r = efn(pdf_path)
                fr["engines"].append(r)
                print(f"OK: {r['total_chars']} chars, {r['total_chunks']} chunks, {r['convert_time_s']}s")
            except Exception as e:
                print(f"ERROR: {str(e)[:150]}")
                fr["engines"].append({"engine": ename, "error": str(e)[:300], "total_chars": 0, "total_chunks": 0})
        all_results.append(fr)

    # Table
    print(f"\n{'='*100}\n{'PDF':<30s} {'Engine':<28s} {'Chars':>8s} {'Chunks':>8s} {'Time(s)':>8s} {'Alpha%':>8s} {'Short%':>8s}\n{'-'*100}")
    for fr in all_results:
        for e in fr["engines"]:
            if "error" in e:
                print(f"  {fr['filename'][:28]:<28s} {e.get('engine','?')[:26]:<26s} {'ERROR':>8s}")
            else:
                print(f"  {fr['filename'][:28]:<28s} {e['engine'][:26]:<26s} {e['total_chars']:>8d} {e['total_chunks']:>8d} {e['convert_time_s']:>8.1f} {e['alpha_ratio']:>8.3f} {e['short_line_ratio']:>8.3f}")
    print(f"{'='*100}")

    out = os.path.join(OUTPUT_DIR, f"ocr_benchmark_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(out, "w") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    print(f"\nGuardado: {out}")


if __name__ == "__main__":
    main()
