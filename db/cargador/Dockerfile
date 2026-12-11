# Imagen del cargador: lee el Parquet con DuckDB y lo envía a PostgreSQL con COPY.
FROM python:3.12-slim
WORKDIR /proyecto/db
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
# El código (db/) y los datos se montan como volúmenes en docker-compose.yml
CMD ["python", "cargar_hechos.py"]
