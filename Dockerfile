FROM python:3.12-slim

COPY requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

ENV FASTMCP_STATELESS_HTTP=true
EXPOSE 8080

CMD ["uvicorn", "server:mcp.streamable_http_app", "--host", "0.0.0.0", "--port", "8080"]