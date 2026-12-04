# Standardized container for Innodata AI Hackathon — Track 2 (PipeForge / PipeSight Ops)
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MPLBACKEND=Agg \
    PIP_NO_CACHE_DIR=1 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

WORKDIR /app

# Lightweight font & runtime support for deterministic Matplotlib PNG rendering
RUN apt-get update && \
    apt-get install -y --no-install-recommends fonts-dejavu-core && \
    rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md requirements.txt ./
COPY src ./src
COPY app ./app
COPY assets ./assets
COPY schemas ./schemas
COPY scripts ./scripts
COPY tests ./tests
COPY reports ./reports
COPY .streamlit ./.streamlit

RUN python -m pip install --upgrade pip && \
    pip install -e ".[dev]"

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health')"

CMD ["streamlit", "run", "app/streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0"]
