#!/bin/bash
# Installs the web shop of Veloatelier Matte on Amazon Linux 2023. EC2 runs this script once as root
# at the first start of the instance, its output lands in /var/log/cloud-init-output.log. In a
# private subnet the instance needs a NAT gateway for the packages, the archive and the APIs of AWS
set -euo pipefail

# The shop comes from the course repo on GitHub
SHOP_ARCHIVE="https://codeload.github.com/ndum/coe/tar.gz/refs/heads/main"
SHOP_PATH="coe-main/apps/shop"

# Settings of the shop for a launch template. An empty value leaves the setting out, so the shop
# keeps its data in SQLite on the instance, which is only enough for one server
SHOP_DB_HOST=""
SHOP_DB_SECRET=""
SHOP_DB_READ_HOST=""
SHOP_CACHE_URL=""
SHOP_BUCKET=""
SHOP_RELEASE=""
SHOP_LANG=""
WORK_MS=""
# Log group for the log of the shop, empty sends nothing to CloudWatch Logs
SHOP_LOG_GROUP=""

dnf install -y python3.14 python3.14-pip
useradd --system --home-dir /opt/shop --shell /sbin/nologin shop
mkdir -p /opt/shop
curl -fsSL "$SHOP_ARCHIVE" | tar -xz -C /opt/shop --strip-components=3 "$SHOP_PATH"
# Certificates of RDS, the shop checks with them that it talks to your database
curl -fsSL -o /opt/shop/rds-ca.pem https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem
python3.14 -m venv /opt/shop/venv
/opt/shop/venv/bin/pip install --quiet -r /opt/shop/requirements.txt

# The instance reads its tag owner with the rights of its instance profile, so the shop shows your
# personal code without an edit of this script. IMDSv2 needs a token first
TOKEN=$(curl -fsS -X PUT http://169.254.169.254/latest/api/token -H "X-aws-ec2-metadata-token-ttl-seconds: 300")
meta() { curl -fsS -H "X-aws-ec2-metadata-token: $TOKEN" "http://169.254.169.254/latest/meta-data/$1"; }
INSTANCE=$(meta instance-id)
REGION=$(meta placement/region)
OWNER=$(aws ec2 describe-tags --region "$REGION" \
  --filters "Name=resource-id,Values=$INSTANCE" "Name=key,Values=owner" \
  --query 'Tags[0].Value' --output text || true)
[ "$OWNER" = "None" ] && OWNER=""
printf 'SHOP_OWNER=%s\nAWS_REGION=%s\n' "${OWNER:-}" "$REGION" > /etc/shop.env
for name in SHOP_DB_HOST SHOP_DB_SECRET SHOP_DB_READ_HOST SHOP_CACHE_URL SHOP_BUCKET SHOP_RELEASE SHOP_LANG WORK_MS; do
  if [ -n "${!name}" ]; then echo "$name=${!name}" >> /etc/shop.env; fi
done

# The CloudWatch agent sends the log of the shop to the log group, one stream per instance. The log
# group with its retention comes from OpenTofu, so the agent only writes into it
if [ -n "$SHOP_LOG_GROUP" ]; then
  dnf install -y amazon-cloudwatch-agent
  cat > /opt/aws/amazon-cloudwatch-agent/etc/shop.json <<EOF
{"logs": {"logs_collected": {"files": {"collect_list": [
  {"file_path": "/var/log/shop/shop.log", "log_group_name": "$SHOP_LOG_GROUP", "log_stream_name": "{instance_id}"}
]}}}}
EOF
  /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 -s \
    -c file:/opt/aws/amazon-cloudwatch-agent/etc/shop.json
fi

# systemd opens the log file before it creates the folders of the service, so the folder exists first
install -d -o shop -g shop /var/log/shop
cp /opt/shop/deploy/shop.service /etc/systemd/system/shop.service
systemctl daemon-reload
systemctl enable --now shop
