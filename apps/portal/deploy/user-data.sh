#!/bin/bash
# Installs the member portal on Amazon Linux 2023. EC2 runs this script once as root at the first
# start of the instance, its output lands in /var/log/cloud-init-output.log
set -euo pipefail

# The portal comes from the course repo on GitHub
PORTAL_ARCHIVE="https://codeload.github.com/ndum/coe/tar.gz/refs/heads/main"
PORTAL_PATH="coe-main/apps/portal"

# Settings of the portal for a launch template, from part 4 on. An empty value leaves the
# setting out, so the portal keeps its data on the instance as in part 2
PORTAL_DB_HOST=""
PORTAL_DB_SECRET=""
PORTAL_BUCKET=""
PORTAL_EVENTS_TABLE=""
PORTAL_LANG=""

dnf install -y python3.14 python3.14-pip
useradd --system --home-dir /opt/portal --shell /sbin/nologin portal
mkdir -p /opt/portal
curl -fsSL "$PORTAL_ARCHIVE" | tar -xz -C /opt/portal --strip-components=3 "$PORTAL_PATH"
# Certificates of RDS, from part 3 on the portal checks with them that it talks to your database
curl -fsSL -o /opt/portal/rds-ca.pem https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem
python3.14 -m venv /opt/portal/venv
/opt/portal/venv/bin/pip install --quiet -r /opt/portal/requirements.txt

# The instance reads its tag owner with the rights of its instance profile, so the portal shows
# your personal code without an edit of this script. IMDSv2 needs a token first
TOKEN=$(curl -fsS -X PUT http://169.254.169.254/latest/api/token -H "X-aws-ec2-metadata-token-ttl-seconds: 300")
meta() { curl -fsS -H "X-aws-ec2-metadata-token: $TOKEN" "http://169.254.169.254/latest/meta-data/$1"; }
INSTANCE=$(meta instance-id)
REGION=$(meta placement/region)
OWNER=$(aws ec2 describe-tags --region "$REGION" \
  --filters "Name=resource-id,Values=$INSTANCE" "Name=key,Values=owner" \
  --query 'Tags[0].Value' --output text || true)
[ "$OWNER" = "None" ] && OWNER=""
printf 'PORTAL_OWNER=%s\nAWS_REGION=%s\n' "${OWNER:-}" "$REGION" > /etc/portal.env
for name in PORTAL_DB_HOST PORTAL_DB_SECRET PORTAL_BUCKET PORTAL_EVENTS_TABLE PORTAL_LANG; do
  if [ -n "${!name}" ]; then echo "$name=${!name}" >> /etc/portal.env; fi
done

cp /opt/portal/deploy/portal.service /etc/systemd/system/portal.service
systemctl daemon-reload
systemctl enable --now portal
