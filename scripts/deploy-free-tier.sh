#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TF_DIR="${ROOT_DIR}/terraform/free-tier"

AWS_REGION="${AWS_REGION:-us-east-1}"
INSTANCE_TYPE="${INSTANCE_TYPE:-t3.micro}"
ENABLE_OBSERVABILITY="${ENABLE_OBSERVABILITY:-false}"
CURRENT_BRANCH="$(git -C "${ROOT_DIR}" rev-parse --abbrev-ref HEAD 2>/dev/null || echo main)"
if [[ "${CURRENT_BRANCH}" == "HEAD" ]]; then
  CURRENT_BRANCH="main"
fi
REPO_REF="${REPO_REF:-${CURRENT_BRANCH}}"
BUDGET_EMAIL="${BUDGET_EMAIL:-}"

for bin in aws terraform curl; do
  if ! command -v "${bin}" >/dev/null 2>&1; then
    echo "ERROR: '${bin}' is required. Install with: brew install awscli hashicorp/tap/terraform" >&2
    exit 1
  fi
done

echo "[1/4] Verifying AWS credentials..."
aws sts get-caller-identity --region "${AWS_REGION}"
# Bridge AWS CLI v2 `aws login` / SSO temporary credentials into Terraform's environment.
if [[ -z "${AWS_ACCESS_KEY_ID:-}" ]]; then
  eval "$(aws configure export-credentials --format env)"
fi

if [[ -z "${ALLOWED_CIDR:-}" ]]; then
  echo "[2/4] Detecting your public IPv4 address for restricted security group..."
  MY_IP="$(curl -fsSL https://checkip.amazonaws.com | tr -d '[:space:]')"
  ALLOWED_CIDR="${MY_IP}/32"
fi
echo "Using allowed_cidr=${ALLOWED_CIDR} (region=${AWS_REGION}, instance_type=${INSTANCE_TYPE})"

echo "[3/4] Initializing Terraform..."
terraform -chdir="${TF_DIR}" init

echo "[4/4] Applying free-tier stack..."
terraform -chdir="${TF_DIR}" apply -auto-approve \
  -var="aws_region=${AWS_REGION}" \
  -var="instance_type=${INSTANCE_TYPE}" \
  -var="allowed_cidr=${ALLOWED_CIDR}" \
  -var="enable_observability=${ENABLE_OBSERVABILITY}" \
  -var="repo_ref=${REPO_REF}" \
  -var="budget_alert_email=${BUDGET_EMAIL}"

echo ""
echo "Deployment initiated! Allow ~5-8 minutes for container builds on t3.micro."
terraform -chdir="${TF_DIR}" output
echo ""
echo "When finished testing, run: ./scripts/destroy-free-tier.sh"
