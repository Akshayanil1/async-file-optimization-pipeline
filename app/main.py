import os
import uuid
import shutil
import redis
import json
from fastapi import FastAPI, UploadFile, File, BackgroundTasks
from fastapi.responses import JSONResponse

app = FastAPI(title="Async File Optimization API")

# Setup Redis connection
# In a real environment, you might use environment variables for host/port
redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

STAGING_DIR = "/root/async-file-optimization-pipeline/staging"

# Ensure staging directory exists
os.makedirs(STAGING_DIR, exist_ok=True)

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    # Generate unique tracking ID
    tracking_id = str(uuid.uuid4())
    
    # Save original filename extension
    ext = os.path.splitext(file.filename)[1] if file.filename else ""
    staged_filename = f"{tracking_id}{ext}"
    staged_filepath = os.path.join(STAGING_DIR, staged_filename)
    
    # Save the file to staging directory (chunked)
    with open(staged_filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Prepare payload for Redis
    payload = {
        "tracking_id": tracking_id,
        "filepath": staged_filepath,
        "original_filename": file.filename
    }
    
    # Push to Redis queue
    redis_client.lpush("optimization_queue", json.dumps(payload))
    
    # Update status in Redis
    redis_client.set(f"status:{tracking_id}", "pending")
    
    return JSONResponse(status_code=202, content={
        "message": "File accepted for optimization.",
        "tracking_id": tracking_id,
        "status": "pending"
    })

@app.get("/status/{tracking_id}")
async def get_status(tracking_id: str):
    status = redis_client.get(f"status:{tracking_id}")
    if not status:
        return JSONResponse(status_code=404, content={"error": "Tracking ID not found"})
        
    return {"tracking_id": tracking_id, "status": status}
