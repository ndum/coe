FROM docker.io/library/python:3.14-slim

LABEL org.opencontainers.image.title="receipts" \
      org.opencontainers.image.description="Receipts of Treuhand Aaregg for the project of the course CoE" \
      org.opencontainers.image.source="https://github.com/ndum/coe" \
      org.opencontainers.image.licenses="MIT"

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY receipts.py gunicorn.conf.py load.py ./
COPY templates templates
COPY static static

# API and worker run as an unprivileged user. Without AWS services the receipts lie in /tmp, which
# is lost with the container. RECEIPTS_ROLE=worker in the task definition turns the API into a worker
USER 10001
ENV PYTHONUNBUFFERED=1 PORT=8080 RECEIPTS_ROLE=api RECEIPTS_DATA_DIR=/tmp/receipts
EXPOSE 8080
CMD ["python", "receipts.py"]
