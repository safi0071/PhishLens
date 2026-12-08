FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PHISHLENS_MODEL_DIR=/app/backend/models
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates \
 && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ ./backend/
# The one feature extractor, at the path app.py expects (<repo>/research).
# Only the two modules the serving path imports: the rest of the package pulls
# in xgboost and the experiment code, which the API does not need.
COPY research/phishlens_audit/__init__.py ./research/phishlens_audit/__init__.py
COPY research/phishlens_audit/urlfeatures.py ./research/phishlens_audit/urlfeatures.py

# Run as an unprivileged user.
RUN useradd --create-home --uid 10001 phishlens && chown -R phishlens /app
USER phishlens

# Render injects PORT; default to 8000 for a plain `docker run`.
ENV PORT=8000
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os,urllib.request,sys; \
      sys.exit(0) if urllib.request.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT','8000'), timeout=4).status == 200 else sys.exit(1)"

# One worker, four threads. Each worker loads its own copy of the model plus
# pandas and scikit-learn; Render's free plan is 512 MB, and two workers would
# duplicate all of that. Threads carry the concurrency instead: the work per
# request is a single-row predict, so it is not CPU-bound.
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-8000} --workers 1 --threads 4 --timeout 60 backend.app:app"]
