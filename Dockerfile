FROM python:3.12-slim

WORKDIR /srv

# No third-party dependencies: the server is stdlib-only on purpose, so the demo
# has no supply chain to audit and starts in under a second.
COPY server/app.py /srv/app.py
COPY data.json /srv/data.json

ENV PORT=8080 \
    STORE_PATH=/srv/data.json \
    PYTHONUNBUFFERED=1

RUN useradd --system --uid 10001 viewer && chown -R viewer /srv
USER viewer

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/healthz').status==200 else 1)"

CMD ["python", "/srv/app.py"]
