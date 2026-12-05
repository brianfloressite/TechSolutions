FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn==23.0.0
COPY . .
ENV PORT=5000
EXPOSE 5000
# 1 worker: la cola de comandos y la caché del Proxy viven en memoria del proceso
CMD ["gunicorn", "-w", "1", "--threads", "4", "-b", "0.0.0.0:5000", "run:app"]
