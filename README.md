# Resume Roast API

A small FastAPI service that accepts a resume PDF, converts its pages to images, and asks OpenAI to roast the resume. MongoDB stores the upload status and generated result; Valkey provides the Redis-compatible queue used by RQ.

## How it works

1. `POST /upload` accepts a file and creates a MongoDB document for it.
2. The API saves the uploaded file under `/mnt/uploads` and enqueues a processing job in Valkey.
3. An RQ worker converts each PDF page to a JPEG using Poppler, then sends the page images to OpenAI (`gpt-4.1`) with a resume-roasting prompt.
4. The worker stores the generated text and processing status in MongoDB.
5. `GET /{file_id}` returns the file name, status, and result.

```text
Client ── upload PDF ──> FastAPI ── metadata ──> MongoDB
                            │
                            ├── PDF ──> /mnt/uploads
                            └── job ──> Valkey/RQ ──> Worker
                                                   ├── PDF pages ──> OpenAI
                                                   └── result/status ──> MongoDB
```

## Requirements

- Docker with Docker Compose, or VS Code with the Dev Containers extension
- An OpenAI API key
- A PDF resume to process

The app container is based on Python 3.12 and installs Poppler utilities for PDF rendering. Python packages are listed in [`requirements.txt`](requirements.txt).

## Run in the Dev Container

1. Open the project in VS Code and choose **Reopen in Container**. The Compose setup starts the `app`, `mongo`, and `valkey` services.
2. In the container terminal, go to the project directory and install Python dependencies:

   ```bash
   cd "/workspaces/Multi Modal Chatbot"
   python -m pip install -r requirements.txt
   ```

3. Create a `.env` file in the project root (it is ignored by Git) and add your key:

   ```dotenv
   OPENAI_API_KEY=your_openai_api_key
   ```

   The worker loads this environment file when started from the project directory. Keep the key private.

4. Start the API and worker in separate container terminals, both from the project directory:

   ```bash
   ./run.sh
   ```

   ```bash
   rq worker
   ```

   The API listens on port `8000`. Forward that port in VS Code if it is not forwarded automatically.

## Run with Docker Compose

The root `Dockerfile` packages the API and its sibling Python modules (`app_queue`, `db`, and `utils`) into the image. Build and start the API together with MongoDB and Valkey:

```bash
docker compose -f docker-compose.prod.yml up --build
```

Set `OPENAI_API_KEY` in the root `.env` file before starting. The Compose setup starts an RQ worker as well as the API. Open `http://localhost:8000/docs` to try the endpoints.

## API

Interactive API documentation is available at `http://localhost:8000/docs`.

### Health check

```http
GET /
```

### Upload a resume PDF

```bash
curl -X POST \
  -F "file=@./resume.pdf" \
  http://localhost:8000/upload
```

The response contains the MongoDB ID:

```json
{"file_id": "your-file-id"}
```

### Get processing status and result

```bash
curl http://localhost:8000/your-file-id
```

The result is populated when processing finishes. The worker must be running for queued jobs to be processed.

## Services and configuration

| Service | Purpose | Connection |
| --- | --- | --- |
| `app` | FastAPI application and RQ worker environment | Port `8000` |
| `mongo` | Upload metadata, status, and generated results | `mongodb://admin:admin@mongo:27017` |
| `valkey` | Redis-compatible RQ job queue | `valkey:6379` |

MongoDB and Valkey use named Docker volumes. Uploaded PDFs and rendered page images are written to `/mnt/uploads`; the current Compose configuration does not persist that directory in a volume.

## Current scope

- The processing code is designed for PDF resumes.
- The prompt asks OpenAI to “roast” the resume; this is not a general-purpose chatbot.
- The Compose file does not start an RQ worker automatically. Start one separately with `rq worker`.
- This repository contains a development setup; production deployment and authentication are not configured.
