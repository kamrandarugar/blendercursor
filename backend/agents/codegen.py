"""Gemini-powered Blender Python + geometry nodes code generation."""

import os
import json
from openai import AsyncOpenAI

_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(
            base_url="https://api.gmi-serving.com/v1",
            api_key=os.environ.get("GMI_API_KEY", "missing_key"),
        )
    return _client


SYSTEM_PROMPT = """You are an expert Blender 4.x Python developer specializing in Geometry Nodes.

You write executable bpy Python scripts that create and configure geometry node trees.

Rules:
1. Always use bpy.ops and bpy.data APIs correctly for Blender 4.x
2. Use node.bl_idname for all node types (e.g. "GeometryNodeMeshCube", "ShaderNodeMath")
3. Always connect nodes via node_group.links.new(output_socket, input_socket)
4. Set node input values via node.inputs["Name"].default_value = value
5. For Geometry Nodes, use modifier type "NODES" on a mesh object
6. Always clean existing nodes before building: ng.nodes.clear()
7. Always end with a GeometryNodeViewer or ensure output is connected to Group Output
8. Use bpy.context.active_object or create a new mesh if none exists
9. Never use deprecated APIs — target Blender 4.0+
10. The script must be self-contained and runnable in Blender's Python console

Common node bl_idnames for reference:
- GeometryNodeMeshCube, GeometryNodeMeshGrid, GeometryNodeMeshCylinder, GeometryNodeMeshSphere
- GeometryNodeMeshCircle, GeometryNodeMeshLine
- GeometryNodeInstanceOnPoints, GeometryNodeDistributePointsOnFaces
- GeometryNodeTransform, GeometryNodeSetPosition
- ShaderNodeMath, ShaderNodeVectorMath, ShaderNodeSeparateXYZ, ShaderNodeCombineXYZ
- GeometryNodeInputPosition, GeometryNodeInputNormal
- GeometryNodeJoinGeometry, GeometryNodeGroup
- NodeGroupInput, NodeGroupOutput
- GeometryNodeSubdivisionSurface, GeometryNodeSubdivide
- GeometryNodeBoundingBox, GeometryNodeConvexHull
- FunctionNodeRandomValue, ShaderNodeValue
- GeometryNodeDeleteGeometry, GeometryNodeSeparateGeometry

Output ONLY the Python script, no explanation, no markdown fences.
"""


async def generate_node_script(
    intent: dict,
    docs_context: list[dict],
    node_tree_state: dict,
    retry_feedback: str = "",
) -> str:
    """Generate a Blender Python script to create the requested geometry nodes."""
    client = _get_client()

    docs_text = "\n\n".join(
        f"--- {d['title']} ---\n{d['text']}" for d in docs_context[:3]
    )

    current_state = json.dumps(node_tree_state, indent=2) if node_tree_state else "empty"

    retry_section = ""
    if retry_feedback:
        retry_section = f"\n\nPREVIOUS ATTEMPT FAILED OR WAS INCORRECT:\n{retry_feedback}\nPlease fix these issues."

    prompt = f"""{SYSTEM_PROMPT}

USER REQUEST:
{intent.get('summary', '')}

Geometry type: {intent.get('geometry_type', 'general')}
Parameters: {json.dumps(intent.get('parameters', {}), indent=2)}
Complexity: {intent.get('complexity', 'medium')}

CURRENT NODE TREE STATE:
{current_state}

RELEVANT BLENDER DOCUMENTATION:
{docs_text if docs_text else 'No docs found — use your training knowledge.'}
{retry_section}

Write the complete, runnable Blender 4.x Python script:"""

    response = await client.chat.completions.create(
        model="google/gemini-3-pro-preview",
        messages=[{"role": "user", "content": prompt}]
    )
    script = response.choices[0].message.content.strip()

    # Strip markdown fences if model added them
    if script.startswith("```"):
        lines = script.split("\n")
        script = "\n".join(lines[1:-1])

    return script
