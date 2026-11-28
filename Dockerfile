FROM python:latest

RUN apt-get update
RUN apt-get install -y poppler-utils

WORKDIR /app

COPY requirements.txt requirements.txt
COPY app/ /app/app/
COPY app_queue/ /app/app_queue/
COPY db/ /app/db/
COPY utils/ /app/utils/

RUN pip install -r requirements.txt

CMD ["/bin/sh", "-c", "python -m app.main" ]