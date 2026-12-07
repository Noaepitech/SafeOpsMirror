FROM python:3.11-alpine as builder
COPY ./requirements.txt /vampi/requirements.txt
WORKDIR /vampi
RUN pip install --no-cache-dir -r requirements.txt

# Build a fresh container, copying across files & compiled parts
FROM python:3.11-alpine
COPY . /vampi
WORKDIR /vampi
COPY --from=builder /usr/local/lib /usr/local/lib
COPY --from=builder /usr/local/bin /usr/local/bin
ENV vulnerable=1
ENV VAMPI_HOST=0.0.0.0

ENTRYPOINT ["python"]
CMD ["app.py"]
