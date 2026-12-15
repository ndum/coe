#!/bin/bash
# Prepares what idea B needs before the first tofu apply and what outlives every tofu destroy: the
# repository coe-<code>-receipts in ECR with the image of the receipts and a self-signed certificate in
# ACM for the load balancer. It runs in CloudShell, which has Docker, after git pull in the course repo:
#   bash ~/coe/apps/receipts/deploy/prepare.sh
#   TAG=1.0.1 bash ~/coe/apps/receipts/deploy/prepare.sh   a new image under a new tag
# The personal code comes from COE_CODE as for the checks, or from the first argument. A second run
# finds the repository, the image and the certificate again and creates none of them twice. At the end
# the script prints the ARN of the certificate and the address of the image for your code and writes
# the certificate to ~/receipts.pem, so curl --cacert ~/receipts.pem checks the load balancer without
# --insecure. PEM names another file for it.
set -euo pipefail
CODE=${1:-${COE_CODE:-}}
if ! [[ $CODE =~ ^[a-z][a-z0-9]{1,11}$ ]]; then
  echo "Set your personal code with export COE_CODE=... or pass it as the first argument" >&2
  exit 1
fi
export AWS_REGION=us-east-1 AWS_PAGER=""
TAG=${TAG:-1.0.0}
PEM=${PEM:-$HOME/receipts.pem}
APP=$(cd "$(dirname "$0")/.." && pwd)
COURSE=$(cd "$APP/../.." && pwd)
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
REPO="coe-$CODE-receipts"
REGISTRY="$ACCOUNT.dkr.ecr.us-east-1.amazonaws.com"
DOMAIN="receipts-$CODE.coe.invalid"

# The repository outlives every tofu destroy as in part 6, so the CLI creates it and the code only
# reads it with a data source
if ! aws ecr describe-repositories --repository-names "$REPO" > /dev/null 2>&1; then
  aws ecr create-repository --repository-name "$REPO" --image-tag-mutability IMMUTABLE \
    --image-scanning-configuration scanOnPush=true \
    --tags Key=course,Value=coe "Key=owner,Value=$CODE" Key=part,Value=project > /dev/null
  echo "created the repository $REPO"
fi
aws ecr put-lifecycle-policy --repository-name "$REPO" \
  --lifecycle-policy-text "$(cat "$COURSE/examples/ecr/lifecycle.json")" > /dev/null

# An immutable tag holds one image for good, so only a missing tag gets a new build
if aws ecr describe-images --repository-name "$REPO" --image-ids "imageTag=$TAG" > /dev/null 2>&1; then
  echo "the image $REPO:$TAG is there already"
else
  aws ecr get-login-password | docker login --username AWS --password-stdin "$REGISTRY" > /dev/null
  docker build --quiet --provenance=false -t "$REPO:$TAG" "$APP" > /dev/null
  docker tag "$REPO:$TAG" "$REGISTRY/$REPO:$TAG"
  docker push "$REGISTRY/$REPO:$TAG" > /dev/null
  echo "pushed the image $REPO:$TAG"
fi

# The lab has no domain of its own, so ACM issues no certificate that browsers trust. A self-signed
# one for every address of a load balancer in us-east-1 encrypts all the same. ACM keeps its private
# key, so the key never lands in the state of OpenTofu, and the name in the domain .invalid, which
# never resolves, finds the certificate again in the next session
CERT=$(aws acm list-certificates \
  --query "CertificateSummaryList[?DomainName=='$DOMAIN'].CertificateArn | [0]" --output text)
if [ "$CERT" = None ]; then
  KEYS=$(mktemp -d)
  # The private key leaves the folder only towards ACM, also when a command fails
  trap 'rm -rf "$KEYS"' EXIT
  openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj "/CN=$DOMAIN" \
    -addext "subjectAltName=DNS:$DOMAIN,DNS:*.us-east-1.elb.amazonaws.com" \
    -keyout "$KEYS/key.pem" -out "$KEYS/cert.pem" 2> /dev/null
  CERT=$(aws acm import-certificate --certificate "fileb://$KEYS/cert.pem" \
    --private-key "fileb://$KEYS/key.pem" \
    --tags Key=course,Value=coe "Key=owner,Value=$CODE" Key=part,Value=project \
    --query CertificateArn --output text)
  echo "imported a self-signed certificate for $DOMAIN into ACM"
fi
aws acm get-certificate --certificate-arn "$CERT" --query Certificate --output text > "$PEM"

echo "certificate  $CERT"
echo "image        $REGISTRY/$REPO:$TAG"
echo "curl --cacert $PEM https://<address of the load balancer>/healthz checks the certificate"
