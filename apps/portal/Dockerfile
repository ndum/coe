FROM docker.io/library/python:3.14-slim

LABEL org.opencontainers.image.title="portal" \
      org.opencontainers.image.description="Member portal of Wolkenwerk Bern for the course CoE" \
      org.opencontainers.image.source="https://github.com/ndum/coe" \
      org.opencontainers.image.licenses="MIT"

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Certificates of RDS, so the portal can check that it talks to the right database
ADD --chmod=644 https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem rds-ca.pem
COPY portal.py gunicorn.conf.py load.py ./
COPY templates templates

# The portal runs as an unprivileged user. Without S3 and RDS it keeps its data in /tmp, which is
# lost with the container
USER 10001
ENV PYTHONUNBUFFERED=1 PORT=8080 PORTAL_DATA_DIR=/tmp/portal PORTAL_DB_CA=/app/rds-ca.pem
EXPOSE 8080
CMD ["gunicorn"]
