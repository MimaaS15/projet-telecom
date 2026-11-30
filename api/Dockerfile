FROM python:3.12-slim AS builder
WORKDIR /build
COPY api/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim
WORKDIR /app
ARG GIT_SHA=local
ENV GIT_SHA=$GIT_SHA
COPY --from=builder /install /usr/local
COPY api/app.py api/app.py
COPY model/model-1.0.0.joblib model/model-1.0.0.joblib
RUN useradd --uid 10001 app
USER app
EXPOSE 8000
HEALTHCHECK CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
CMD ["uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000"]
