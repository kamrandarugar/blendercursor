"""
Blendsor Backend — FastAPI + WebSocket + Prefect orchestration.
"""

import asyncio
import json
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.flows.generate_nodes import generate_geometry_nodes_flow

app = FastAPI(title="Blendsor API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Active WebSocket clients (frontend connections) ──────────────────────────

_frontend_clients: dict[str, WebSocket] = {}

async def broadcast(client_id: str, event: dict):
    ws = _frontend_clients.get(client_id)
    if ws:
        try:
            await ws.send_json(event)
        except Exception:
            _frontend_clients.pop(client_id, None)

# ─── REST Endpoints ───────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "mode": "headless_run"}

class GenerateRequest(BaseModel):
    message: str
    client_id: str


class ExecuteScriptRequest(BaseModel):
    script: str


@app.post("/execute_script")
async def execute_script(req: ExecuteScriptRequest):
    """Send the accepted script to the Blender addon. Call this after the user approves the script."""
    addon_url = "http://127.0.0.1:9001"
    try:
        async with httpx.AsyncClient() as client:
            # Verify the Blendsor addon is actually listening (not some other app on 9001)
            health = await client.get(f"{addon_url}/health", timeout=3.0)
            if health.status_code != 200:
                return {"success": False, "error": f"Addon returned status {health.status_code}. Is Blender open with Blendsor addon enabled?"}
            data = health.json()
            if data.get("service") != "blendsor-addon":
                return {"success": False, "error": "Port 9001 is in use by another app, not the Blendsor addon. Stop other apps using 9001, open Blender, and enable the Blendsor addon."}

            response = await client.post(
                f"{addon_url}/execute",
                json={"script": req.script},
                timeout=30.0,
            )
            response.raise_for_status()
            return {"success": True, "message": "Script sent to Blender. Check the 3D Viewport and System Console (Window > Toggle System Console)."}
    except httpx.ConnectError:
        return {"success": False, "error": "Cannot connect to port 9001. Open Blender, enable the Blendsor addon (Edit > Preferences > Add-ons), and make sure the BlendAgent sidebar shows 'Listening on Port: 9001'."}
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.post("/generate")
async def generate(req: GenerateRequest):
    """Kick off the geometry node generation flow."""
    client_id = req.client_id

    async def run_flow():
        steps = [
            ("classify", "Analyzing prompt context..."),
            ("search", "Querying Exa for Blender patterns..."),
            ("codegen", "Generating bpy node script..."),
            ("complete", "Complete — review and run in Blender"),
        ]

        await broadcast(client_id, {"type": "flow_start", "steps": [s[0] for s in steps]})

        for step_id, label in steps:
            await broadcast(client_id, {"type": "step_start", "step": step_id, "label": label})

        try:
            result = await generate_geometry_nodes_flow(message=req.message)

            await broadcast(client_id, {
                "type": "flow_complete",
                "success": result.get("success", False),
                "script": result.get("script", ""),
                "node_tree": result.get("node_tree", {}),
                "viewport": result.get("viewport", ""),
                "intent": result.get("intent", {}),
                "analysis": result.get("analysis", {}),
                "validation": result.get("validation", {}),
                "attempt": result.get("attempt", 1),
            })
        except Exception as e:
            await broadcast(client_id, {
                "type": "flow_error",
                "error": str(e),
            })

    asyncio.create_task(run_flow())
    return {"status": "started", "client_id": client_id}

# ─── WebSocket for real-time frontend streaming ──────────────────────────────


@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await websocket.accept()
    _frontend_clients[client_id] = websocket

    try:
        # Keep connection alive
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)

            if msg.get("type") == "ping":
                await websocket.send_json({"type": "pong"})

    except WebSocketDisconnect:
        _frontend_clients.pop(client_id, None)
