FROM python:3.13.7-slim-trixie 
WORKDIR /app
COPY . .
ENTRYPOINT [ "python", "server.py" ]
