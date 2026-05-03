"""Test E2E concurrente: sube un PDF mientras escucha el SSE en paralelo.

Valida que /analyze + /stream funcionen juntos en hilos concurrentes.
Requiere backend corriendo en localhost:18005 (docker compose up -d backend).

Ejecutar desde la raiz: `.venv/bin/python scripts/test_robot.py`
"""
from pathlib import Path
import requests
import threading
import time
import sseclient

ROOT = Path(__file__).resolve().parent.parent
PDF_PATH = ROOT / "test_data" / "caso_pagare_sintetico.pdf"
CLIENT_ID = "robot_test"
BASE_URL = "http://localhost:18005"


def listen_stream():
    url = f"{BASE_URL}/stream/{CLIENT_ID}"
    print(f"[stream] Conectando a {url}")
    try:
        response = requests.get(url, stream=True, timeout=300)
        client = sseclient.SSEClient(response)
        for event in client.events():
            data_preview = event.data[:200].replace("\n", " ")
            print(f"[stream] event={event.event} data={data_preview}")
            if event.event in ("final_result", "error"):
                break
    except Exception as e:
        print(f"[stream] ERROR: {e}")


def upload_file():
    time.sleep(1)  # Esperar a que el listener este listo
    url = f"{BASE_URL}/analyze/{CLIENT_ID}"
    print(f"[upload] POST {url} con {PDF_PATH.name}")
    try:
        with open(PDF_PATH, "rb") as f:
            res = requests.post(url, files={"file": f}, timeout=30)
        print(f"[upload] {res.status_code} {res.text}")
    except Exception as e:
        print(f"[upload] ERROR: {e}")


if __name__ == "__main__":
    if not PDF_PATH.exists():
        raise SystemExit(f"PDF de test no encontrado: {PDF_PATH}")

    t1 = threading.Thread(target=listen_stream)
    t2 = threading.Thread(target=upload_file)

    t1.start()
    t2.start()

    t1.join()
    t2.join()
    print("Test concurrente finalizado.")
