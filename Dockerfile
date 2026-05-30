FROM python:3.12-slim

WORKDIR /app

# 依存関係を先にコピーしてレイヤーキャッシュを効かせる
COPY pyproject.toml ./
RUN pip install --no-cache-dir -e .

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
