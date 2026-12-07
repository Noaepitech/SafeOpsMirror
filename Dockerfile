# Base image pinned by tag and digest (SAF-21, Decision Log 2026-12-07): the tag says
# which version, the digest guarantees the content. Python 3.13 is not usable yet:
# the pinned SQLAlchemy 2.0.2 fails at import on it.
ARG PYTHON_IMAGE=python:3.12-alpine@sha256:c5ba3deef00c7758561a0f03c26f44f10589263d40e732b8748e0d1f38f6dd89

# Build stage: dependencies are installed into a separate prefix, so that only
# the application packages are copied to the final image.
FROM ${PYTHON_IMAGE} AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Final stage: no build tool and no package manager, runs as a non-root user.
FROM ${PYTHON_IMAGE}
RUN addgroup -S -g 10001 vampi \
    && adduser -S -u 10001 -G vampi -h /vampi vampi \
    && python -m pip uninstall -y pip setuptools wheel
COPY --from=builder /install /usr/local
WORKDIR /vampi
COPY --chown=vampi:vampi . /vampi
ENV vulnerable=1 \
    VAMPI_HOST=0.0.0.0
USER 10001:10001
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/', timeout=2)"]
ENTRYPOINT ["python"]
CMD ["app.py"]
