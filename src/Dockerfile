FROM python:3.13-slim

# tzdata: the TZ setting only works with it, and local timestamps depend on TZ
RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml ./
COPY p1_usb_reader ./p1_usb_reader
RUN pip install --no-cache-dir --root-user-action=ignore .

CMD ["python", "-m", "p1_usb_reader"]
