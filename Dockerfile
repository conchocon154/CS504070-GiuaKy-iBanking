# Một image dùng chung cho cả 6 tiến trình; docker-compose chọn service bằng lệnh chạy.
FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY services/ services/
COPY scripts/ scripts/
COPY db/ db/
COPY --from=web /web/dist frontend/dist
ENV PYTHONUNBUFFERED=1
