FROM python:3.11-slim

RUN pip install --no-cache-dir kserve==0.14.1 httpx

COPY app.py /app.py

ENTRYPOINT ["python", "/app.py"]