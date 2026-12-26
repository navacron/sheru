FROM python:3.12-slim
RUN apt-get update \
    && apt-get install -y --no-install-recommends git curl ripgrep \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir pytest==8.4.1
WORKDIR /app
COPY app/ /app/
COPY make_orders.py /tmp/make_orders.py
RUN python /tmp/make_orders.py 110000 /app/orders.csv && rm /tmp/make_orders.py \
    && git init -q && git add -A \
    && git -c user.name=task -c user.email=task@example.com commit -qm "Task files"
