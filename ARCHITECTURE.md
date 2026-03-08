# Blendsor — Architecture & Process Map

Blendsor is an **AI-powered Geometry Node IDE** that turns natural language into Blender Geometry Nodes. You type what you want (e.g. “Generate a dark glowing abstraction…”); the system classifies intent, fetches Blender docs, generates a `bpy` Python script, and runs it in Blender (live addon or headless).

---

## What the Application Does

| Layer | Role |
|-------|------|
| **User** | Types a prompt in the web UI (e.g. “scatter cubes on a grid”). |
| **Frontend** | Sends the prompt to the backend, shows pipeline steps and generated script; optionally shows a viewport image. |
| **Backend** | Runs an orchestrated pipeline: classify intent → search docs → generate code → execute in Blender. |
| **Blender** | Runs the generated Python script (via addon HTTP or headless), producing or modifying Geometry Nodes. |

End-to-end: **Natural language → Blender Geometry Nodes** with minimal manual steps.

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              USER (Browser)                                       │
└─────────────────────────────────────────────────────────────────────────────────┘
                    │                                    │
                    │ HTTP POST /generate                │ WebSocket /ws/{client_id}
                    │ (message, client_id)               │ (flow_start, step_start,
                    ▼                                    │  flow_complete, flow_error)
┌─────────────────────────────────────────────────────────────────────────────────┐
│  FRONTEND (Vite + React)                                                          │
│  • App.tsx          — Layout, header "Blendsor"                                    │
│  • Composer         — Prompt input, calls generate()                              │
│  • ActivityBar      — Pipeline steps (classify → search → codegen → execute …)   │
│  • Viewport         — Rendered result (base64 image when available)               │
│  • CodeViewer       — Generated script (GENERATED_SCRIPT.PY)                       │
│  • useAgentStream   — WebSocket + REST; startFlow, advanceStep, completeFlow     │
│  • agentStore       — Zustand: clientId, steps, generations, currentViewport      │
└─────────────────────────────────────────────────────────────────────────────────┘
                    │
                    │ POST /generate
                    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  BACKEND (FastAPI, port 8000)                                                     │
│  • main.py         — FastAPI app, /health, POST /generate, WebSocket /ws/{id}    │
│  • broadcast()     — Sends events to frontend WebSocket by client_id              │
│  • generate_geometry_nodes_flow (Prefect) — main pipeline                         │
└─────────────────────────────────────────────────────────────────────────────────┘
                    │
        ┌───────────┼───────────┬───────────────────┐
        ▼           ▼           ▼                   ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────────────────────┐
│ intent.py    │ │ search.py    │ │ codegen.py   │ │ generate_nodes.py (flow)     │
│ (Gemini)     │ │ (Exa)        │ │ (Gemini)     │ │ → task_execute()              │
│ classify     │ │ Blender docs │ │ bpy script   │ │   HTTP POST localhost:9001    │
└──────────────┘ └──────────────┘ └──────────────┘ └──────────────────────────────┘
                                                                  │
                                                                  │ POST /execute
                                                                  │ { "script": "..." }
                                                                  ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  BLENDER ADDON (addon/__init__.py) — Port 9001                                    │
│  • HTTP server, path /execute                                                    │
│  • AgentRequestHandler: parse JSON → script → bpy.app.timers.register(exec)      │
│  • execute_generated_script(script) — exec(script, {"bpy": bpy, ...})             │
│  • Panel: "Blendsor Status" in View3D sidebar                                    │
└─────────────────────────────────────────────────────────────────────────────────┘
                    │
                    │ runs inside Blender process
                    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  BLENDER 4.x                                                                      │
│  • Geometry Nodes on active object                                                │
│  • Script creates/edits node tree via bpy                                         │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Process Flow (Pipeline)

The main pipeline is **Prefect flow** `generate_geometry_nodes_flow` in `backend/flows/generate_nodes.py`:

```
  ┌─────────────────┐
  │ User message    │
  └────────┬────────┘
           │
           ▼
  ┌─────────────────┐     ┌──────────────────────────────────────────────┐
  │ 1. classify_intent│────▶ Intent, summary, geometry_type, search_query │
  │    (Gemini)       │     (intent.py → GMI API)                         │
  └────────┬─────────┘     └──────────────────────────────────────────────┘
           │
           ▼
  ┌─────────────────┐     ┌──────────────────────────────────────────────┐
  │ 2. search_docs   │────▶ Blender docs snippets (Exa: docs.blender.org,  │
  │    (Exa)         │     blender.stackexchange, etc.)                  │
  └────────┬─────────┘     └──────────────────────────────────────────────┘
           │
           ▼
  ┌─────────────────┐     ┌──────────────────────────────────────────────┐
  │ 3. generate_code│────▶ Single bpy Python script (codegen.py, Gemini) │
  │    (Gemini)      │     Self-contained, Blender 4.x                   │
  └────────┬─────────┘     └──────────────────────────────────────────────┘
           │
           ▼
  ┌─────────────────┐     ┌──────────────────────────────────────────────┐
  │ 4. execute       │────▶ POST http://localhost:9001/execute            │
  │    (HTTP → Addon)│     Addon runs script in Blender main thread       │
  └────────┬─────────┘     └──────────────────────────────────────────────┘
           │
           ▼
  ┌─────────────────┐
  │ Return result   │  success, script, node_tree, viewport (optional), intent
  └─────────────────┘
```

Steps 1–4 are wrapped as Prefect tasks; the backend broadcasts `step_start` / `flow_complete` (or `flow_error`) to the frontend over WebSocket.

---

## Component Map

| Component | Path | Responsibility |
|-----------|------|----------------|
| **Frontend** | `frontend/src/` | React UI, Composer, Viewport, CodeViewer, ActivityBar; WebSocket + REST client. |
| **Agent store** | `frontend/src/store/agentStore.ts` | Zustand: clientId, wsConnected, steps, generations, currentViewport, currentNodeTree. |
| **useAgentStream** | `frontend/src/hooks/useAgentStream.ts` | WebSocket to `/ws/{clientId}`, POST /generate, maps events to store (advanceStep, completeFlow, failFlow). |
| **Backend API** | `backend/main.py` | FastAPI: /health, POST /generate (starts flow, broadcasts to WS), WebSocket /ws/{client_id}. |
| **Flow** | `backend/flows/generate_nodes.py` | Prefect flow: classify → search → codegen → execute (HTTP to addon). |
| **Intent** | `backend/agents/intent.py` | Gemini: user message → JSON (intent, summary, geometry_type, search_query, …). |
| **Search** | `backend/agents/search.py` | Exa: search Blender docs/sites; returns title, url, text snippets. |
| **Codegen** | `backend/agents/codegen.py` | Gemini: intent + docs + node state → single bpy script (Blender 4.x). |
| **Visual** | `backend/agents/visual.py` | Gemini vision: analyze viewport image, validate vs intent (used when viewport capture is available). |
| **Blender runner** | `backend/blender_runner.py` | Headless Blender execution (optional path); current flow uses addon HTTP. |
| **Addon** | `addon/__init__.py` | HTTP server :9001, POST /execute → run script in Blender main thread. |

---

## Data Flow (Sequence)

1. User submits prompt in **Composer** → `generate(message)` in `useAgentStream`.
2. Frontend **POSTs** to `/generate` with `{ message, client_id }`.
3. Backend starts **Prefect flow** in background; keeps **WebSocket** for that `client_id`.
4. For each step, backend **broadcasts** `{ type: "step_start", step, label }` → **ActivityBar** updates.
5. Flow runs: **classify** → **search** → **codegen** → **execute** (HTTP to addon).
6. Addon receives **POST /execute** with `{ script }`, runs script in Blender.
7. Flow finishes; backend **broadcasts** `flow_complete` with script, node_tree, viewport, intent, etc.
8. Frontend **completeFlow(result)** → **CodeViewer** shows script, **Viewport** shows image if present, **ActivityBar** marks steps done.

---

## Visual Architecture Diagram

Below is a Mermaid diagram you can render in any Markdown viewer (e.g. GitHub, VS Code):

```mermaid
flowchart TB
    subgraph User
        Browser[Browser]
    end

    subgraph Frontend["Frontend (React + Vite)"]
        App[App.tsx]
        Composer[Composer]
        ActivityBar[ActivityBar]
        Viewport[Viewport]
        CodeViewer[CodeViewer]
        useAgentStream[useAgentStream]
        agentStore[(agentStore)]
    end

    subgraph Backend["Backend (FastAPI :8000)"]
        API[main.py]
        Flow[generate_geometry_nodes_flow]
        API --> Flow
    end

    subgraph Agents["Agents"]
        Intent[intent.py\nGemini]
        Search[search.py\nExa]
        Codegen[codegen.py\nGemini]
        Visual[visual.py\nGemini Vision]
    end

    subgraph Addon["Blender Addon (:9001)"]
        HTTP[HTTP /execute]
        Exec[execute_generated_script]
        HTTP --> Exec
    end

    subgraph Blender["Blender 4.x"]
        Bpy[bpy / Geometry Nodes]
    end

    Browser --> Composer
    Composer --> useAgentStream
    useAgentStream --> agentStore
    agentStore --> ActivityBar
    agentStore --> Viewport
    agentStore --> CodeViewer

    useAgentStream -->|POST /generate| API
    useAgentStream -->|WebSocket| API

    Flow --> Intent
    Flow --> Search
    Flow --> Codegen
    Flow -->|POST /execute| HTTP

    Exec --> Bpy
```

---

## Summary

- **Blendsor** = React UI + FastAPI backend + Prefect pipeline + Blender addon (and optional headless runner).
- **Process**: Prompt → classify intent (Gemini) → search Blender docs (Exa) → generate bpy script (Gemini) → execute in Blender (addon HTTP or headless).
- **Live execution** is via the **Blendsor addon** in Blender: it listens on port 9001 and runs the generated script in the main thread, so the user sees Geometry Nodes update in Blender in real time.
