# PhishLens backend.
#
# model.pkl is NOT baked into the image: it is produced by `python train.py`
# from the PhiUSIIL CSV, which is not redistributed. Mount it at /app/model.pkl
# or run train.py in a build step that has the dataset available. Without it
# the API starts and /health reports model_ready=false.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=5000

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py urlfeatures.py train.py ./

# Run as an unprivileged user.
RUN useradd --create-home --uid 10001 phishlens && chown -R phishlens /app
USER phishlens

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os,urllib.request,sys; \
      sys.exit(0) if urllib.request.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT','5000'), timeout=4).status == 200 else sys.exit(1)"

# Single worker by default: each worker loads its own copy of model.pkl.
CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT:-5000} --workers 1 --threads 4 --timeout 60 app:app"]
