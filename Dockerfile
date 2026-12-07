# Docker Hardened Images (DHI, Community tier), pinned by tag and digest (SAF-21,
# Decision Log 2026-12-07). Building needs a free Docker account: docker login dhi.io
# Python 3.13 is not usable yet: the pinned SQLAlchemy 2.0.2 fails at import on it.
ARG BUILD_IMAGE=dhi.io/python:3.12-alpine3.23-dev@sha256:15ff4e6139bbe7b713557e19c4b5167a8987bdb6eb28a711e1b629723e2ade99
ARG RUNTIME_IMAGE=dhi.io/python:3.12-alpine3.23@sha256:e64ecee8f8561e94c2e449b1119b7cfc49665077415d8e9af8cfe311abff24b8

# Build stage (dev variant: shell, pip, root). --ignore-installed puts every
# dependency in the prefix, even those the dev image already contains, because the
# runtime image does not have them.
FROM ${BUILD_IMAGE} AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --ignore-installed --prefix=/install -r requirements.txt

# Final stage (runtime variant): no shell, no pip, non-root user 65532 by default.
FROM ${RUNTIME_IMAGE}
COPY --from=builder /install/lib/python3.12/site-packages /usr/lib/python3.12/site-packages
WORKDIR /vampi
COPY --chown=65532:65532 . /vampi
ENV vulnerable=1 \
    VAMPI_HOST=0.0.0.0
USER 65532:65532
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/', timeout=2)"]
ENTRYPOINT ["python"]
CMD ["app.py"]
