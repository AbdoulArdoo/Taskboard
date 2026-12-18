FROM python:3.12
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
ENV TASKBOARD_API_KEY=dev-key-not-for-prod
EXPOSE 8000
CMD uvicorn app.main:app --host 0.0.0.0 --port 8000
