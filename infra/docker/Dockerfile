FROM python:3.13.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
COPY pyproject.toml README.md ./
COPY requirements ./requirements
COPY src ./src
RUN pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu -r requirements/application.txt -e .
COPY configs ./configs
COPY .streamlit ./.streamlit
COPY scripts ./scripts
RUN useradd --uid 10001 --create-home maintidoc && mkdir -p data/private artifacts && chown -R maintidoc:maintidoc /app
USER maintidoc
CMD ["python", "-m", "uvicorn", "maintidoc.api.full_app:app", "--host", "0.0.0.0", "--port", "8003", "--workers", "1"]
