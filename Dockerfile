FROM python:3.15-slim

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1

RUN pip install --no-cache-dir uv

WORKDIR /app

# 先只拷贝依赖清单，利用 Docker 构建缓存
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-install-project --no-dev

# 再拷贝项目代码并安装项目本身
COPY . .
RUN uv sync --frozen --no-dev

EXPOSE 8000

CMD [".venv/bin/python", "-m", "uvicorn", "intercvs.api:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8000"]
