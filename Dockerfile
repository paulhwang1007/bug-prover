# The sandbox every test runs in. It never contains the project being tested.
# Build: docker build -t bugprover-sandbox - < Dockerfile
FROM python:3.12-slim
RUN pip install --no-cache-dir pytest==8.4.2
ENV PYTHONDONTWRITEBYTECODE=1
