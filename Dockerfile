# ---------- 阶段 1: 构建阶段 ----------
FROM python:3.11-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --prefix=/install -r requirements.txt


# ---------- 阶段 2: 运行阶段 ----------
FROM python:3.11-slim

WORKDIR /app

# 从构建阶段复制已安装的 Python 包
COPY --from=builder /install /usr/local

# 复制应用代码
COPY app/ ./app/

# 创建非 root 用户
RUN groupadd -r appuser && useradd -r -g appuser -d /app appuser \
    && mkdir -p /app/chroma_db /app/uploads \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 3001

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3001"]