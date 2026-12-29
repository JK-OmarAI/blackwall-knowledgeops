FROM python:3.11-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp DATA_DIR=/var/lib/desk
RUN useradd -u 10001 --no-create-home desk && install -d -m 700 -o desk -g desk /var/lib/desk
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir --only-binary=:all: -r requirements.txt && python -m pip check
COPY scripts/model.py scripts/model.py
RUN python scripts/model.py && chgrp desk model model/* && chmod 0550 model && chmod 0440 model/*
COPY main.py guard.py engine.py parse.py ocr_worker.py ./
COPY web/ web/
USER 10001:10001
RUN python -c "from scripts.model import verify; verify()"
EXPOSE 8000
CMD ["python","-m","uvicorn","main:app","--host","0.0.0.0","--port","8000","--no-access-log","--no-proxy-headers","--ws","none"]
