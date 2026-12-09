FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt /app/
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && mkdir /data && chown 65532:65532 /data
COPY event_api.py ledger_mcp.py handoff_bridge.py integration_client.py demo_server.py demo.html /app/
COPY scripts /app/scripts
COPY tests /app/tests
USER 65532:65532
VOLUME ["/data"]
EXPOSE 8000
CMD ["python", "demo_server.py", "--host", "0.0.0.0", "--port", "8000", "--db", "/data/events.sqlite3"]
