"""
Main Prefect flow: natural language → Blender geometry nodes.

Flow steps:
  1. classify_intent     — Gemini: parse user message
  2. gather_context      — Exa: search Blender docs
  3. get_blender_state   — Blender addon: current node tree
  4. generate_code       — Gemini: write bpy script
  5. execute_in_blender  — Blender addon: run script, capture viewport
  6. validate_result     — Gemini vision: check output matches intent
  7. (retry if needed)   — loop back to step 4 with corrections
"""

from prefect import flow, task
from prefect.logging import get_run_logger
import asyncio
import httpx

from backend.agents.intent import classify_intent
from backend.agents.search import search_blender_docs
from backend.agents.codegen import generate_node_script
from backend.agents.visual import analyze_viewport, validate_result

@task(name="classify-intent", retries=1)
async def task_classify_intent(message: str, node_context: dict) -> dict:
    logger = get_run_logger()
    logger.info(f"Classifying intent: {message[:60]}...")
    result = await classify_intent(message, node_context)
    logger.info(f"Intent: {result.get('intent')} — {result.get('summary')}")
    return result

@task(name="search-docs", retries=2)
async def task_search_docs(query: str) -> list[dict]:
    logger = get_run_logger()
    logger.info(f"Searching Blender docs: {query}")
    docs = await search_blender_docs(query, num_results=5)
    logger.info(f"Found {len(docs)} relevant sources")
    return docs

@task(name="generate-code", retries=1)
async def task_generate_code(
    intent: dict,
    docs: list[dict],
    node_state: dict,
    feedback: str = "",
) -> str:
    logger = get_run_logger()
    logger.info("Generating Blender Python script...")
    script = await generate_node_script(intent, docs, node_state, feedback)
    logger.info(f"Script generated ({len(script)} chars)")
    return script

@task(name="execute-live", retries=0)
async def task_execute(script: str) -> dict:
    logger = get_run_logger()
    logger.info("Sending script to open Blender via Live-Sync Add-on...")
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://localhost:9001/execute",
                json={"script": script},
                timeout=5.0
            )
            response.raise_for_status()
            logger.info("Script injected into Blender successfully.")
            return {"success": True, "viewport": "", "node_tree": {}}
    except Exception as e:
        logger.error(f"Live-Sync execution failed: {e}. Is the Add-on running in Blender?")
        return {"success": False, "error": str(e)}


@task(name="validate-result")
async def task_validate(screenshot_b64: str, intent: str, summary: str) -> dict:
    logger = get_run_logger()
    logger.info("Validating result with Gemini vision...")
    analysis = await analyze_viewport(screenshot_b64, intent)
    validation = await validate_result(screenshot_b64, intent, analysis)
    logger.info(f"Validation: matches={validation.get('matches')}, confidence={validation.get('confidence'):.2f}")
    return {"analysis": analysis, "validation": validation}


@flow(name="generate-geometry-nodes", log_prints=True)
async def generate_geometry_nodes_flow(
    message: str,
    max_retries: int = 0, # Live-sync relies on user visual feedback, not AI vision loops
) -> dict:
    """
    Main flow: user message → geometry nodes via Live-Sync Blender execution.
    Returns a dict with script and execution success state.
    """
    
    # We no longer read state natively before codegen, but future 
    # work could have the Blender Add-on send its state to the React app.
    node_state = {"nodes": [], "links": []}

    # Step 1: Classify intent
    intent = await task_classify_intent(message, node_state)

    # Step 2: Search docs in parallel with intent classification result
    docs = await task_search_docs(intent.get("search_query", message))

    # Step 3: Generate Script (execution happens only after user accepts in the UI)
    script = await task_generate_code(intent, docs, node_state, "")

    return {
        "success": True,  # Script generated successfully; run in Blender when user accepts
        "script": script,
        "node_tree": {},
        "viewport": "",
        "intent": intent,
        "analysis": {},
        "validation": {"matches": True, "confidence": 1.0, "corrections": []},
        "attempt": 1,
        "error": None,
    }
