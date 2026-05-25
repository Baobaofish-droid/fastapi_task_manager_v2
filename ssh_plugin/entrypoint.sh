#!/bin/bash
# Container entrypoint: start sshd in background, then launch FastAPI service.

set -e

# Start SSH daemon in background
/usr/sbin/sshd -D &

# Start FastAPI application
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
