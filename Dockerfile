FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8795 \
    CHRONOS_DATA_DIR=/app/data

COPY memory_engine.py chronos_mcp_server.py web_ui.py chronos_install.py cli.py benchmark.py checkout_config.json KNOWN_LIMITATIONS.md ./

RUN mkdir -p /app/data

EXPOSE 8795

CMD ["python3", "web_ui.py", "--host", "0.0.0.0", "--port", "8795"]
