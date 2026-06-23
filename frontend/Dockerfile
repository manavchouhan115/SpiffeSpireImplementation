FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY frontend/app.py .

RUN addgroup --gid 1003 appgroup && \
    adduser --disabled-password --uid 1003 --ingroup appgroup appuser
USER 1003

EXPOSE 5000

CMD ["python", "app.py"]
