FROM python:3.10-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    gcc \
    binutils \
    procps \
    patch \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY . .

RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 8000 22

USER root
RUN chmod +x ssh_plugin/*.sh && ssh_plugin/install_ssh.sh
ENTRYPOINT ["ssh_plugin/entrypoint.sh"]
