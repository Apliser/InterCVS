FROM python:3.15-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_INDEX_URL=https://mirrors.cloud.tencent.com/pypi/simple

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

# 直接走镜像源安装运行依赖（不依赖 uv / PyPI 官方源）
RUN pip install --no-cache-dir \
    "fastapi>=0.169.0" \
    "uvicorn[standard]>=0.58.0" \
    "openai>=3.76.1" \
    "pymysql>=1.2.4" \
    "python-dotenv>=1.2.5" \
    "pydantic>=2.14.4"

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "intercvs.api:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8000"]
