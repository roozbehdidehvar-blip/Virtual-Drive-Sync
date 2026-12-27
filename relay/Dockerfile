FROM python:3.12-slim
WORKDIR /app
COPY server.py .
ENV HOST=0.0.0.0 PORT=8080 DRIVE_STORAGE=/data
EXPOSE 8080
CMD ["python", "server.py"]
