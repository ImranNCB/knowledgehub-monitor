FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir 'psutil>=6,<8'
COPY collector/collector.py /app/collector.py
RUN mkdir -p /data && chown 1000:1000 /data
USER 1000:1000
CMD ["python", "-u", "/app/collector.py"]
