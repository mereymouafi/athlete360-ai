FROM python:3.10-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements*.txt ./
ARG APP_REQUIREMENTS=requirements-app.txt
RUN pip install --no-cache-dir -r "$APP_REQUIREMENTS"
COPY app ./app
COPY .streamlit ./.streamlit
RUN useradd --create-home athlete
USER athlete
