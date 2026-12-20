#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TF_DIR="${ROOT_DIR}/terraform/free-tier"
AWS_REGION="${AWS_REGION:-us-east-1}"

for bin in aws terraform; do
  if ! command -v "${bin}" >/dev/null 2>&1; then
    echo "ERROR: '${bin}' is required. Install with: brew install awscli hashicorp/tap/terraform" >&2
    exit 1
  fi
done

echo "[1/2] Verifying AWS credentials..."
aws sts get-caller-identity --region "${AWS_REGION}"
# Bridge AWS CLI v2 `aws login` / SSO temporary credentials into Terraform's environment.
if [[ -z "${AWS_ACCESS_KEY_ID:-}" ]]; then
  eval "$(aws configure export-credentials --format env)"
fi

echo "[2/2] Destroying all free-tier resources..."
terraform -chdir="${TF_DIR}" destroy -auto-approve \
  -var="aws_region=${AWS_REGION}" \
  -var="allowed_cidr=127.0.0.1/32"

echo "All free-tier resources have been destroyed."
