FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY payment/app.py .

# Phase 5: run as a dedicated UID so SPIRE's unix WorkloadAttestor
# can uniquely identify this service via unix:uid:1001.
# Each service gets a different UID: payment=1001, order=1002, frontend=1003.
RUN addgroup --gid 1001 appgroup && \
    adduser --disabled-password --uid 1001 --ingroup appgroup appuser
USER 1001

EXPOSE 5002

CMD ["python", "app.py"]
