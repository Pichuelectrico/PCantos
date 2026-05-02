import os, time, math, signal, sys, threading
import cupy as cp

# Parámetros
DURATION_SEC = int(os.getenv("DURATION_SEC", "75"))
VRAM_GB = float(os.getenv("VRAM_GB", "8"))
CHUNK_MB = int(os.getenv("CHUNK_MB", "256"))
COMPMAT_M = int(os.getenv("COMPMAT_M", "4096"))
TOUCH_INTERVAL_MS = int(os.getenv("TOUCH_INTERVAL_MS", "250"))
SAFETY_FREE_MB = int(os.getenv("SAFETY_FREE_MB", "512"))

stop_flag = False

def handle_sig(signum, frame):
    global stop_flag
    stop_flag = True

for sig in (signal.SIGINT, signal.SIGTERM):
    signal.signal(sig, handle_sig)

def human_mb(x): return f"{x/1024/1024:.1f} MB"

def allocate_vram(target_mb, chunk_mb, safety_mb):
    """Reserva VRAM en bloques hasta target_mb dejando un colchón safety_mb."""
    bufs = []
    while not stop_flag:
        free_b, total_b = cp.cuda.runtime.memGetInfo()
        free_mb = free_b / (1024*1024)
        need_mb = target_mb - sum(arr.nbytes for arr in bufs) / (1024*1024)
        if need_mb <= 0:
            break
        # Respeta colchón
        if free_mb - safety_mb < chunk_mb:
            # No hay espacio seguro; intenta con bloques más pequeños
            small_mb = max(16, min(chunk_mb // 2, int(free_mb - safety_mb)))
            if small_mb < 16:
                break
            block = cp.empty((small_mb*1024*1024,), dtype=cp.uint8)
            bufs.append(block)
        else:
            block = cp.empty((chunk_mb*1024*1024,), dtype=cp.uint8)
            bufs.append(block)
        # Toca el bloque para materializarlo
        block.fill(123)
    return bufs

def touch_worker(bufs):
    """Mantiene activos los buffers para que no se desalojen."""
    interval = TOUCH_INTERVAL_MS / 1000.0
    i = 0
    while not stop_flag:
        if bufs:
            arr = bufs[i % len(bufs)]
            # Lee/escribe una pequeña porción
            arr[::4096] = (arr[::4096] + 1) & 0xFF
            i += 1
        time.sleep(interval)

def compute_worker():
    """Carga de cómputo con GEMM en bucle para estresar SMs."""
    # Matrices algo más pequeñas que la VRAM reservada para evitar OOM
    n = COMPMAT_M
    # Si no cabe, reduce dinámicamente
    while not stop_flag:
        try:
            a = cp.random.random((n, n), dtype=cp.float32)
            b = cp.random.random((n, n), dtype=cp.float32)
            break
        except cp.cuda.memory.OutOfMemoryError:
            n = max(1024, n // 2)
            if n <= 1024:
                # Último intento mínimo razonable
                a = cp.random.random((n, n), dtype=cp.float32)
                b = cp.random.random((n, n), dtype=cp.float32)
                break

    while not stop_flag:
        c = a @ b  # GEMM
        # Operación adicional para forzar uso sostenido
        a = cp.tanh(c + a)
        b = cp.tanh(c + b)
        cp.cuda.get_current_stream().synchronize()

def main():
    global stop_flag
    start = time.monotonic()

    # Calcula objetivo de VRAM
    target_mb_req = int(VRAM_GB * 1024)
    free_b, total_b = cp.cuda.runtime.memGetInfo()
    free_mb = int(free_b / (1024*1024))
    target_mb = max(0, min(target_mb_req, free_mb - SAFETY_FREE_MB))

    print(f"[gpu-stress] Total VRAM: {human_mb(total_b)} | Libre: {human_mb(free_b)}")
    print(f"[gpu-stress] Intentando reservar ~{target_mb} MB (pedido {target_mb_req} MB) con bloques de {CHUNK_MB} MB")

    bufs = allocate_vram(target_mb, CHUNK_MB, SAFETY_FREE_MB)
    reserved_mb = int(sum(arr.nbytes for arr in bufs) / (1024*1024))
    free_b2, _ = cp.cuda.runtime.memGetInfo()
    print(f"[gpu-stress] Reservado: {reserved_mb} MB | Libre ahora: {human_mb(free_b2)}")

    t_touch = threading.Thread(target=touch_worker, args=(bufs,), daemon=True)
    t_comp = threading.Thread(target=compute_worker, daemon=True)
    t_touch.start()
    t_comp.start()

    # Mantén por la duración establecida
    while not stop_flag and (time.monotonic() - start) < DURATION_SEC:
        time.sleep(0.2)

    # Limpieza: libera buffers y memoria de CuPy
    print("[gpu-stress] Limpiando y liberando VRAM…")
    stop_flag = True
    # Espera un instante a que terminen los hilos
    time.sleep(0.5)
    bufs.clear()
    # Libera pools de memoria de CuPy
    try:
        cp.get_default_memory_pool().free_all_blocks()
        cp.cuda.runtime.deviceSynchronize()
    except Exception as e:
        print(f"[gpu-stress] Aviso al liberar: {e}", file=sys.stderr)

    dur = time.monotonic() - start
    print(f"[gpu-stress] Finalizado en {dur:.1f}s. VRAM debería quedar libre.")

if __name__ == "__main__":
    main()

