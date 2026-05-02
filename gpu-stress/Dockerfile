# Imagen con toolkit completo (headers + nvrtc + nvcc)
FROM nvidia/cuda:12.8.0-devel-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Herramientas básicas para compilar (nvrtc/ptx incluirán headers)
RUN apt-get update && apt-get install -y --no-install-recommends \
      python3 python3-pip python3-dev git ca-certificates build-essential \
    && rm -rf /var/lib/apt/lists/*

# CuPy para CUDA 12.x (compatible con 12.8)
RUN pip3 install --no-cache-dir "cupy-cuda12x>=13.0,<14.0"

WORKDIR /app
# Copia tus scripts
COPY stress_gpu.py entrypoint.sh /app/
RUN chmod +x /app/entrypoint.sh

# Valores por defecto (puedes sobreescribir con -e)
ENV DURATION_SEC=75 \
    VRAM_GB=8 \
    CHUNK_MB=256 \
    COMPMAT_M_FROM_ENV=4096 \
    TOUCH_INTERVAL_MS=250 \
    SAFETY_FREE_MB=512

# Para mantener compatibilidad con el script original que lee COMPMAT_M
ENV COMPMAT_M=$COMPMAT_M_FROM_ENV

ENTRYPOINT ["/app/entrypoint.sh"]

