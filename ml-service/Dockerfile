# PhishLens research microservice — Python inference tier.
#
# Build context is the REPOSITORY ROOT, not ./ml-service, so the image can copy
# the single canonical feature extractor from research/ instead of vendoring a
# second copy. Two extractors that drift apart is exactly the train/serve skew
# this project documents, so there is only ever one.

FROM python:3.12-slim

ARG APP_VERSION=v1.0.0
ENV APP_VERSION=${APP_VERSION} \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PHISHLENS_MODEL_DIR=/app/models \
    PORT=5000

WORKDIR /app

RUN apt-get update \
 && apt-get install -y --no-install-recommends curl ca-certificates \
 && rm -rf /var/lib/apt/lists/*

COPY ml-service/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY ml-service/ ./
# Preserve the package path so `from phishlens_audit.urlfeatures import ...`
# resolves exactly as it does in the research tree. One extractor, one import
# path, no vendored second copy.
RUN mkdir -p phishlens_audit && touch phishlens_audit/__init__.py
COPY research/phishlens_audit/urlfeatures.py ./phishlens_audit/urlfeatures.py

# --create-home matters: gunicorn's control server writes under $HOME, and
# without it the master logs 'Permission denied: /home/phishlens' on boot.
RUN useradd --uid 10001 --create-home --shell /usr/sbin/nologin phishlens \
 && chown -R phishlens:phishlens /app /home/phishlens
USER 10001

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD curl -fsS http://localhost:5000/health || exit 1

# One worker, four threads: each worker loads its own copy of the model, and a
# t2.micro has 1 GB. Measured resident set with one worker is ~263 MiB.
CMD ["gunicorn", "-w", "1", "--threads", "4", "-b", "0.0.0.0:5000", \
     "--timeout", "60", "app:app"]
