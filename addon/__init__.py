import bpy
import threading
import json
import logging
import queue
from http.server import HTTPServer, BaseHTTPRequestHandler

bl_info = {
    "name": "Blendsor Receiver",
    "description": "Live-Sync HTTP receiver for the Agentic UI Web App",
    "author": "Antigravity",
    "version": (1, 0),
    "blender": (4, 0, 0),
    "location": "View3D > Sidebar > BlendAgent",
    "category": "Development",
}

PORT = 9001
httpd = None
server_thread = None
LOG = logging.getLogger(__name__)

# Thread-safe queue: HTTP handler (background) puts script here; main thread runs it.
_script_queue = queue.Queue()

# -------------------------------------------------------------------
# Core Execution Engine (Runs in Main Thread only)
# -------------------------------------------------------------------
def execute_generated_script(script_content: str):
    """Executes the AI generated script. Must run on Blender's main thread."""
    print(f"[Blendsor] Executing script ({len(script_content)} bytes)")
    try:
        exec(script_content, {"bpy": bpy, "__builtins__": __builtins__})
        print("[Blendsor] Script finished successfully. Check the 3D Viewport.")
    except Exception as e:
        print(f"[Blendsor] ERROR: {e}")
        LOG.error(f"Execution Error: {str(e)}")
        import traceback
        traceback.print_exc()


def _drain_script_queue():
    """Called by a timer on the main thread; runs any script that was queued by the HTTP server."""
    try:
        while True:
            script = _script_queue.get_nowait()
            execute_generated_script(script)
    except queue.Empty:
        pass
    return 0.2  # Run again in 0.2s to check for more scripts


# -------------------------------------------------------------------
# HTTP Server (Runs in Background Thread — must NOT call bpy)
# -------------------------------------------------------------------
class AgentRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/health' or self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({
                "service": "blendsor-addon",
                "status": "ok",
                "port": PORT,
            }).encode('utf-8'))
        else:
            self.send_error(404, "Endpoint not found")

    def do_POST(self):
        if self.path == '/execute':
            # Log immediately so we know the addon received the request (check Blender System Console)
            print("[Blendsor] HTTP: POST /execute received")
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            
            try:
                payload = json.loads(post_data.decode('utf-8'))
                script = payload.get('script', '')
                
                if not script:
                    self.send_error(400, "Missing 'script' field in JSON payload")
                    return
                
                _script_queue.put(script)
                print(f"[Blendsor] Script queued ({len(script)} bytes). Main thread will run it shortly.")
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "success", "message": "Script queued for execution"}).encode('utf-8'))
                
            except json.JSONDecodeError:
                self.send_error(400, "Invalid JSON payload")
            except Exception as e:
                self.send_error(500, f"Internal Server Error: {str(e)}")
        else:
            self.send_error(404, "Endpoint not found")

    def log_message(self, format, *args):
        pass

def start_server():
    global httpd
    print(f"Starting Blendsor Receiver on port {PORT}...")
    try:
        httpd = HTTPServer(('127.0.0.1', PORT), AgentRequestHandler)
        httpd.serve_forever()
    except Exception as e:
        print(f"Failed to start receiver server: {e}")

def stop_server():
    global httpd
    if httpd is not None:
        print("Stopping Blendsor Receiver...")
        httpd.shutdown()
        httpd.server_close()
        httpd = None

# -------------------------------------------------------------------
# UI Panel
# -------------------------------------------------------------------
class BLENDAGENT_PT_MainPanel(bpy.types.Panel):
    bl_label = "Blendsor Status"
    bl_idname = "BLENDAGENT_PT_MainPanel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'BlendAgent'
    
    def draw(self, context):
        layout = self.layout
        layout.label(text="Agentic Engine Connected", icon='URL')
        
        box = layout.box()
        if server_thread and server_thread.is_alive():
            box.label(text=f"Listening on Port: {PORT}", icon='PLAY')
            box.label(text="Ready to receive code...", icon='MODIFIER')
            box.separator()
            box.label(text="When you click Run in Blender:", icon='INFO')
            box.label(text="• Result appears in this 3D Viewport")
            box.label(text="• Logs/errors: Window > Toggle System Console")
        else:
            box.label(text="Receiver Offline", icon='ERROR')

# -------------------------------------------------------------------
# Registration
# -------------------------------------------------------------------
classes = (
    BLENDAGENT_PT_MainPanel,
)

def register():
    global server_thread
    
    for cls in classes:
        bpy.utils.register_class(cls)
        
    if server_thread is None or not server_thread.is_alive():
        server_thread = threading.Thread(target=start_server, daemon=True)
        server_thread.start()
    
    # Main-thread timer: drain script queue every 0.2s (registered from main thread here)
    if not bpy.app.timers.is_registered(_drain_script_queue):
        bpy.app.timers.register(_drain_script_queue, persistent=True)
    
    print("Blendsor Receiver registered. Open Window > Toggle System Console to see execution logs.")

def unregister():
    global server_thread
    
    if bpy.app.timers.is_registered(_drain_script_queue):
        bpy.app.timers.unregister(_drain_script_queue)
    
    for cls in classes:
        bpy.utils.unregister_class(cls)
        
    stop_server()
    if server_thread is not None:
        server_thread.join(timeout=2.0)
        server_thread = None
        
    print("Blendsor Receiver unregistered.")

if __name__ == "__main__":
    register()
