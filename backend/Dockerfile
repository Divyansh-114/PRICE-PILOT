FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv/price-pilot
COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
 && useradd --create-home --uid 10001 pilot \
 && mkdir -p /srv/price-pilot/original_ml /srv/price-pilot/runtime \
 && chown -R pilot:pilot /srv/price-pilot
COPY backend ./backend
COPY original_ml/README.md original_ml/cardekho_imputated.csv original_ml/random_forest_model.pkl.gz ./original_ml/
ENV PYTHONPATH=/srv/price-pilot/backend
USER pilot
EXPOSE 8000
CMD ["sh", "-c", "python -m alembic -c backend/alembic.ini upgrade head && exec python -m uvicorn app.main:app --host 0.0.0.0 --port \"${PORT:-8000}\""]
