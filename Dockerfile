FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
COPY static static
USER 65534
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--threads", "4", "--timeout", "0", "app:app"]
