# The program as it runs on Google Cloud, and the same on the Mac: docs/decisions/0022
FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76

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
