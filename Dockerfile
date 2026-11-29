FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
COPY artifacts/ artifacts/
ENV PYTHONUNBUFFERED=1
# SERVICE=api (default) or ui. Cloud Run supplies $PORT.
CMD ["sh", "-c", "if [ \"$SERVICE\" = ui ]; then exec streamlit run service.py --server.port=$PORT --server.address=0.0.0.0 --server.headless=true; else exec uvicorn api:app --host 0.0.0.0 --port $PORT; fi"]
