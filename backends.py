# backends.py
# Run several of these on different ports to act as your backend pool.
# Usage: python backends.py 9001
#        python backends.py 9002
#        python backends.py 9003

import sys
from fastapi import FastAPI
import uvicorn

PORT = int(sys.argv[1])
BACKEND_ID = f"backend-{PORT}"

app = FastAPI()

@app.get("/")
def handle():
    return {"served_by": BACKEND_ID}

@app.get("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")