# ADR 0001: Platform & AIOps Architecture

- **Status:** Accepted
- **Date:** 2026-12-20

## Context

The repository started as a documentation-only blueprint for evolving Roboshop into a cloud-native platform with observability and AI-assisted operations. Existing working artifacts already live in sibling repositories (`roboshop-docker`, `roboshop-docs`, `terraform-module-vpc`, `terraform-module-sg`).

## Decision

1. **Reuse existing Roboshop microservices** (10 available in `services/`; `dispatch` tracked as optional/disabled until `dispatch-v3.zip` source is imported) rather than rewriting them.
2. **Use Docker Compose** (`docker/docker-compose.yaml`) for local development and **Helm + Argo CD** (`helm/`) for Kubernetes/EKS GitOps deployments.
3. **Reuse pinned Terraform modules** (`terraform-module-vpc`, `terraform-module-sg`) plus `terraform-aws-modules/eks/aws` with private worker/control-plane subnets and disabled-by-default public API access.
4. **Implement the AIOps core engine in pure Python stdlib** (`aiops/app/{anomaly,correlator,dependencies,rca}.py`) behind a FastAPI HTTP layer (`aiops/app/main.py`) and runnable CLI (`aiops/app/cli.py`).
5. **Enforce safety-by-default:** LLM summaries (`AIOPS_ENABLE_LLM`) and automated remediation (`AIOPS_AUTO_REMEDIATION`) are **disabled by default**; all recommendations must cite observable evidence (metric values, alert names, dependency paths).

## Consequences

- Core AIOps logic can be executed and unit-tested anywhere with zero third-party dependencies.
- Infrastructure and container configs remain reviewable before incurring AWS costs.
- External tooling (`docker`, `helm`, `terraform`, AWS credentials) is required for end-to-end build and deployment validation.
