# Start with Python 3.12, the same major version as Ubuntu on DOCKER01.
FROM python:3.12-slim

WORKDIR /app

# Install only the packages needed for the dashboard.
COPY dashboard/requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# Copy the Flask app and its HTML page into the image.
COPY dashboard/ .

EXPOSE 5001

# Gunicorn serves the Flask app on the container network.
CMD ["gunicorn", "--bind", "0.0.0.0:5001", "app:app"]
