# Usar una imagen de Python oficial
FROM python:3.12-slim

# Instalar dependencias del sistema necesarias para Docling y Milvus
RUN apt-get update && apt-get install -y \
    build-essential \
    libmagic1 \
    tesseract-ocr \
    tesseract-ocr-spa \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copiar requerimientos e instalar (usando el contexto de la raíz del proyecto)
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el CONTENIDO de la carpeta backend al directorio de trabajo /app
# Al hacer COPY backend/ . los archivos como main.py quedan en /app/main.py
COPY backend/ .

# Exponer el puerto de FastAPI
EXPOSE 8000

# Comando para iniciar el servidor
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
