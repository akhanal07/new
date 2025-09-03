import asyncio
import os
from fastapi import FastAPI, WebSocket
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
from starlette.websockets import WebSocketDisconnect

app = FastAPI()
templates = Jinja2Templates(directory="templates")

LOG_FILE = "sample.log"
clients: list[WebSocket] = []   # store connected clients


# Serve the HTML page
@app.get("/")
async def get_home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


# Utility: Read last N lines efficiently (works for huge files)
def tail(filename, n=10):
    with open(filename, "rb") as f:
        f.seek(0, os.SEEK_END)
        filesize = f.tell()
        block_size = 1024
        data = b""
        while filesize > 0 and data.count(b"\n") <= n:
            read_size = min(block_size, filesize)
            f.seek(filesize - read_size, os.SEEK_SET)
            data = f.read(read_size) + data
            filesize -= read_size
        return data.decode(errors="ignore").splitlines()[-n:]


# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    clients.append(websocket)

    # Send last 10 lines when client connects
    last_lines = tail(LOG_FILE, 10)
    for line in last_lines:
        await websocket.send_text(line)

    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        clients.remove(websocket)
        print("Client disconnected")


# Background task: watch log file and broadcast new lines
async def log_watcher():
    with open(LOG_FILE, "r") as f:
        f.seek(0, os.SEEK_END)  # start from end of file
        while True:
            line = f.readline()
            if line:
                # Broadcast new line to all clients
                for ws in list(clients):  # copy list in case some disconnect
                    try:
                        await ws.send_text(line.strip())
                    except:
                        clients.remove(ws)
            else:
                await asyncio.sleep(0.5)


# Start background watcher when server starts
@app.on_event("startup")
async def start_watcher():
    asyncio.create_task(log_watcher())
