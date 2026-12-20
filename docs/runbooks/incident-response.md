# Incident Response Runbook — Intelligent Roboshop

## Safety Policy

- AIOps analysis is **advisory only**. Automated remediation is disabled (`AIOPS_AUTO_REMEDIATION=false`).
- Always verify root-cause hypotheses against live logs, metrics, and pod status before restarting or scaling workloads.

## Quick Triage

1. Run local/offline analysis against exported metrics & alerts:
   ```bash
   python3 -m aiops.app.cli --sample tests/sample_data.json
   ```
2. Check service status in Docker Compose:
   ```bash
   docker compose -f docker/docker-compose.yaml ps
   ```
3. Check pod health in Kubernetes:
   ```bash
   kubectl get pods,svc -n roboshop
   kubectl logs -n roboshop deployment/<service> --tail=100
   ```

## Service-Specific Checks

### `mongodb` / `catalogue` / `user`
- Verify `mongodb` health: `mongosh --quiet --eval "db.adminCommand('ping')"`.
- If `catalogue` or `user` fail readiness together, check `mongodb` first (shared upstream dependency).

### `redis` / `cart` / `user`
- Verify `redis-cli ping` returns `PONG`.
- Note `cart` depends on both `redis` and `catalogue`.

### `mysql` / `shipping`
- Verify `mysqladmin ping` and that the `cities` database and `shipping` user exist.
- Check `shipping` logs for JDBC connection timeouts or credential mismatches against `JpaConfig.java`.

### `rabbitmq` / `payment` (/ `dispatch`)
- Verify `rabbitmq-diagnostics -q ping`.
- Confirm `AMQP_USER` and `AMQP_PASS` match the Secret or `.env` configuration.

### `frontend`
- Verify Nginx upstream DNS names (`catalogue`, `user`, `cart`, `shipping`, `payment`) resolve on port `8080`.
