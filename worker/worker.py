import os
import json
import redis
import time
import subprocess
from PIL import Image

redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

PUBLIC_DIR = "/root/async-file-optimization-pipeline/public"

# Ensure public directory exists
os.makedirs(PUBLIC_DIR, exist_ok=True)

def optimize_image(input_path, output_path):
    with Image.open(input_path) as img:
        # Convert to RGB if necessary (e.g. for JPEGs from RGBA)
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        img.save(output_path, optimize=True, quality=60)

def optimize_pdf(input_path, output_path):
    # Use Ghostscript for PDF compression
    cmd = [
        "gs", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.4",
        "-dPDFSETTINGS=/screen", "-dNOPAUSE", "-dQUIET", "-dBATCH",
        f"-sOutputFile={output_path}", input_path
    ]
    subprocess.run(cmd, check=True)

def process_queue():
    print("Worker started, waiting for jobs...", flush=True)
    while True:
        try:
            # Block and wait for a task
            _, task_json = redis_client.brpop("optimization_queue")
            task = json.loads(task_json)
            
            tracking_id = task["tracking_id"]
            filepath = task["filepath"]
            original_filename = task.get("original_filename", "")
            
            print(f"Processing {tracking_id} - {filepath}", flush=True)
            redis_client.set(f"status:{tracking_id}", "processing")
            
            ext = os.path.splitext(filepath)[1].lower()
            output_filename = f"{tracking_id}{ext}"
            output_path = os.path.join(PUBLIC_DIR, output_filename)
            
            try:
                if ext in ['.jpg', '.jpeg', '.png']:
                    optimize_image(filepath, output_path)
                elif ext == '.pdf':
                    optimize_pdf(filepath, output_path)
                else:
                    # For unsupported files, just move them as-is
                    import shutil
                    shutil.copy2(filepath, output_path)
                
                # Delete original raw file
                if os.path.exists(filepath):
                    os.remove(filepath)
                
                print(f"Completed {tracking_id} -> {output_path}", flush=True)
                # Update status
                redis_client.set(f"status:{tracking_id}", "complete")
                
            except Exception as e:
                print(f"Error processing {tracking_id}: {str(e)}", flush=True)
                redis_client.set(f"status:{tracking_id}", f"failed: {str(e)}")
                
        except Exception as e:
            print(f"Worker error: {str(e)}", flush=True)
            time.sleep(1)

if __name__ == "__main__":
    process_queue()
