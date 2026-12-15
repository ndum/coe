FROM docker.io/library/python:3.14-slim

LABEL org.opencontainers.image.title="shop" \
      org.opencontainers.image.description="Web shop of Veloatelier Matte for the project of the course CoE" \
      org.opencontainers.image.source="https://github.com/ndum/coe" \
      org.opencontainers.image.licenses="MIT"

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Certificates of RDS, so the shop can check that it talks to the right database
ADD --chmod=644 https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem rds-ca.pem
COPY shop.py gunicorn.conf.py load.py ./
COPY templates templates
COPY static static

# The shop runs as an unprivileged user. Without RDS it keeps its data in /tmp, which is lost with
# the container
USER 10001
ENV PYTHONUNBUFFERED=1 PORT=8080 SHOP_DATA_DIR=/tmp/shop SHOP_DB_CA=/app/rds-ca.pem
EXPOSE 8080
CMD ["gunicorn"]
