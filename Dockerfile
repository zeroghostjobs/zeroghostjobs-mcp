FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml server.py README.md LICENSE ./

RUN pip install --no-cache-dir .

CMD ["python3", "server.py"]
