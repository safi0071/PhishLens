FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PHISHLENS_MODEL_DIR=/app/backend/models
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates \
 && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ ./backend/
COPY research/phishlens_audit/urlfeatures.py ./backend/urlfeatures.py
EXPOSE 8000
CMD ["gunicorn","-w","2","-b","0.0.0.0:8000","--timeout","60","backend.app:app"]
