FROM python:3.11-slim

WORKDIR /opt/aiops

RUN addgroup --system aiops && adduser --system --ingroup aiops aiops

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=aiops:aiops app ./app

ENV AIOPS_ENABLE_LLM="false" \
    AIOPS_AUTO_REMEDIATION="false"

USER aiops
EXPOSE 8090

HEALTHCHECK --interval=15s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8090/health', timeout=3)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8090"]
