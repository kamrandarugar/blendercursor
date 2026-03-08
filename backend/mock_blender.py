import asyncio
import json
import websockets
import time

"""
Mock Blender Server for Demoing Blendsor without Blender installed.

Simulates the basic geometry node endpoints so the FastAPI backend can connect.
"""

_connected_clients = set()


def mock_node_tree_state():
    return {
        "object": "MockCube",
        "node_group": "Geometry Nodes",
        "nodes": [
            {
                "name": "GeometryNodeGroupInput",
                "type": "NodeGroupInput",
                "label": "Group Input",
                "location": [-200, 0],
                "inputs": [],
                "outputs": [{"name": "Geometry", "type": "NodeSocketGeometry"}]
            },
            {
                "name": "GeometryNodeMeshCube",
                "type": "GeometryNodeMeshCube",
                "label": "Cube",
                "location": [0, 0],
                "inputs": [{"name": "Size", "type": "NodeSocketVector"}],
                "outputs": [{"name": "Mesh", "type": "NodeSocketGeometry"}]
            },
            {
                "name": "GeometryNodeGroupOutput",
                "type": "NodeGroupOutput",
                "label": "Group Output",
                "location": [200, 0],
                "inputs": [{"name": "Geometry", "type": "NodeSocketGeometry"}],
                "outputs": []
            }
        ],
        "links": [
            {
                "from_node": "GeometryNodeMeshCube",
                "from_socket": "Mesh",
                "to_node": "GeometryNodeGroupOutput",
                "to_socket": "Geometry"
            }
        ],
    }


def generate_mock_image():
    # Return a 1x1 transparent png for the mock viewport
    return "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="


async def ws_handler(websocket):
    _connected_clients.add(websocket)
    print(f"[MockBlender] Client connected: {websocket.remote_address}")
    try:
        async for raw in websocket:
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue

            msg_type = msg.get("type")

            if msg_type == "ping":
                await websocket.send(json.dumps({"type": "pong"}))

            elif msg_type == "get_state":
                state = mock_node_tree_state()
                await websocket.send(json.dumps({"type": "state", "data": state}))

            elif msg_type == "execute":
                script = msg.get("script", "")
                cb_id = msg.get("id", str(time.time()))
                
                print(f"[MockBlender] Executing script: {script[:50]}...")
                await asyncio.sleep(1) # simulate some work

                await websocket.send(json.dumps({
                    "type": "result",
                    "success": True,
                    "error": None,
                    "callback_id": cb_id,
                    "node_tree": mock_node_tree_state(),
                    "viewport": generate_mock_image()
                }))

    except Exception as e:
        print(f"[MockBlender] WS error: {e}")
    finally:
        _connected_clients.discard(websocket)


async def main():
    port = 9001
    async with websockets.serve(ws_handler, "localhost", port):
        print(f"[MockBlender] Mock server listening on ws://localhost:{port}")
        await asyncio.Future()  # run forever

if __name__ == "__main__":
    asyncio.run(main())
