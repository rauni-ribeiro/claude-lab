from fastapi import FastAPI , WebSocket
from agents.ben import get_ben_response

app = FastAPI()



@app.get("/")
async def home():
    return {"message": "Hello World"}

@app.get("/health")
async def health():
    return {"message": "Server is healthy"}

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    while True:
        data = await ws.receive_text()
        response = get_ben_response(data)
        await ws.send_text(response)
        