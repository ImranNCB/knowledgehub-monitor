FROM python:3.12-slim
WORKDIR /app
COPY local_api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY local_api/app.py ./app.py
USER 1000:1000
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]
