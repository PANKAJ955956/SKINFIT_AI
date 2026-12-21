FROM python:3.12-slim
WORKDIR /app
ENV PYTHONPATH=/app PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends libglib2.0-0 libgl1 libegl1 libgles2 libgomp1 libportaudio2 libxcb1 libxrender1 libxext6 libsm6 && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ /app/
COPY data/ /data/
ARG INCLUDE_MODELS=true
RUN if [ "$INCLUDE_MODELS" = "true" ]; then python scripts/models.py /models && python scripts/embeddings.py /models; fi
RUN useradd -m skinfit
USER skinfit
EXPOSE 8000
CMD ["sh","-c","alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
