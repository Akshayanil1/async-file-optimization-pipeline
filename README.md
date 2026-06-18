# Asynchronous File Optimization Pipeline

This project provides a robust, scalable backend for handling large file uploads (such as heavy images or PDFs). Instead of processing files synchronously (which blocks the server and causes timeouts), the pipeline accepts the file, returns an immediate success response, and offloads the heavy lifting (compression, optimization) to a background worker using Redis.

## Architecture

1. **Nginx:** Configured to accept large client body sizes for uploads and proxy requests to the API. It also directly serves the final optimized files from the `/public` directory to bypass application overhead.
2. **API (FastAPI):** Receives the raw uploaded file, streams it to disk in a `/staging` directory, and pushes a task containing the file path into a Redis List (`optimization_queue`).
3. **Worker (Python):** Listens to the Redis List using `BRPOP`. It picks up tasks, optimizes images using `Pillow` and PDFs using `Ghostscript`, moves the compressed file to the `/public` directory, and deletes the original raw file.

## Requirements

- Python 3.9+
- Redis Server
- Nginx
- Ghostscript (for PDF compression)

## Setup

1. Install system dependencies:
   ```bash
   sudo apt-get install redis-server nginx ghostscript
   ```
2. Create virtual environment and install packages:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
3. Start Redis Server (if not already running).

## Running the Pipeline

1. **Start the API:**
   ```bash
   uvicorn app.main:app --reload
   ```

2. **Start the Background Worker:**
   ```bash
   python worker/worker.py
   ```

3. **Configure and Start Nginx:**
   Copy the `nginx/nginx.conf` or start Nginx with it:
   ```bash
   nginx -c $(pwd)/nginx/nginx.conf
   ```

## Usage

**1. Upload a file:**
```bash
curl -X POST -F "file=@large_image.jpg" http://localhost:8080/api/upload
```
Returns a `tracking_id`.

**2. Check status:**
```bash
curl http://localhost:8080/api/status/{tracking_id}
```

**3. Download optimized file:**
Once the status is `complete`, download it directly from Nginx:
```bash
curl -O http://localhost:8080/public/{tracking_id}.jpg
```
