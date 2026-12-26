# The program as it runs on Google Cloud, and the same on the Mac: docs/decisions/0022
FROM python:3.15-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --require-hashes -r requirements.txt

COPY main.py config.yaml ./
COPY podcast ./podcast

# No rights inside the container beyond its own files
RUN useradd --create-home --uid 1000 podcast && mkdir private && chown podcast private
USER podcast

ENTRYPOINT ["python", "main.py"]
CMD ["check"]
