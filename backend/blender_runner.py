import asyncio
import json
import os
import tempfile
import base64
import subprocess
from pathlib import Path

# Provide a mock fallback image if Blender is not installed on the host
MOCK_IMAGE_B64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="

class BlenderRunner:
    """
    Executes Python scripts headlessly via Blender's CLI.
    """
    def __init__(self, blender_path: str = "blender"):
        self.blender_path = blender_path
        # Use MacOS default path if 'blender' isn't in PATH but is in Applications
        if not self._is_executable_in_path(self.blender_path):
            mac_path = "/Applications/Blender.app/Contents/MacOS/Blender"
            if os.path.exists(mac_path):
                self.blender_path = mac_path

    def _is_executable_in_path(self, cmd: str) -> bool:
        from shutil import which
        return which(cmd) is not None

    async def execute_script(self, script: str) -> dict:
        """Runs the script in headless Blender and captures the viewport."""
        
        # If Blender is completely missing, return a simulated successful run 
        # so the hackathon demo continues to function without failing.
        if not self._is_executable_in_path(self.blender_path):
            print("[Warning] Blender executable not found. Mocking execution for demo purposes.")
            await asyncio.sleep(2)  # Simulate execution time
            return {
                "success": True,
                "viewport": MOCK_IMAGE_B64,
                "node_tree": {"nodes": [], "links": []},
                "error": None
            }

        # Create temporary files for the script and the output image
        with tempfile.NamedTemporaryFile(suffix=".py", delete=False, mode="w") as script_file:
            # We inject code to force a render to a specific temporary file at the end of the script
            b64_img_path = script_file.name.replace(".py", ".png")
            
            # The script the AI generated
            script_file.write(script)
            script_file.write("\n\n")
            
            # Injection to capture the result
            injection = f"""
import bpy
import os

# Set render settings for viewport capture
bpy.context.scene.render.resolution_x = 800
bpy.context.scene.render.resolution_y = 600
bpy.context.scene.render.filepath = r"{b64_img_path}"

try:
    bpy.ops.render.opengl(write_still=True)
except Exception as e:
    print("RENDER_ERROR:", e)
"""
            script_file.write(injection)
            script_path = script_file.name

        try:
            # Run headless blender
            # blender --background --python script.py
            cmd = [
                self.blender_path,
                "--background",
                "--python",
                script_path
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                return {
                    "success": False,
                    "error": stderr.decode() if stderr else stdout.decode(),
                    "viewport": "",
                    "node_tree": {}
                }

            # Read the output image
            viewport_b64 = ""
            if os.path.exists(b64_img_path):
                with open(b64_img_path, "rb") as f:
                    viewport_b64 = base64.b64encode(f.read()).decode()
                os.unlink(b64_img_path)

            return {
                "success": True,
                "viewport": viewport_b64,
                "node_tree": {}, # We no longer extract the graph natively
                "error": None
            }
            
        finally:
            if os.path.exists(script_path):
                os.unlink(script_path)
