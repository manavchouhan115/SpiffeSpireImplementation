FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY order/app.py .

RUN addgroup --gid 1002 appgroup && \
    adduser --disabled-password --uid 1002 --ingroup appgroup appuser
USER 1002

EXPOSE 5001

CMD ["python", "app.py"]
