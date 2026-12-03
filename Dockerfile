FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-cache
COPY app.py calls.py score.py themes.py ./
COPY web web
COPY data data
# Not root; data/ stays writable because a refresh saves new calls and scores there.
RUN useradd --create-home app && chown -R app /app/data
USER app
ENV HOST=0.0.0.0 PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
EXPOSE 8765
CMD ["python", "app.py"]
