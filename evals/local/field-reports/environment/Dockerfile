FROM python:3.12-slim
RUN apt-get update \
    && apt-get install -y --no-install-recommends git curl ripgrep \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir pytest==8.4.1
WORKDIR /app
COPY app/ /app/
RUN cd /app && python make_reports.py reports && rm make_reports.py
RUN git init -q && git add -A \
    && git -c user.name=task -c user.email=task@example.com commit -qm "Task files"
