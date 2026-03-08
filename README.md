# Blendsor

Blendsor is an AI-powered Geometry Node IDE. It connects an external React frontend, FastAPI/Prefect backend, and an intelligent agent to your Blender viewport in real-time, allowing you to generate Geometry Nodes by just typing.

## Project Structure
- `addon/`: 	The Blender addon that spins up a local HTTP receiver for script execution.
- `backend/`: 	The FastAPI + Prefect orchestration logic and AI code generation.
- `frontend/`: 	The Vite React UI containing the chat, viewer, and node graph.

## Setup Instructions

### 1. Configure the Environment
Ensure your `.env` is populated with correct API keys in the project root:
```env
GEMINI_API_KEY=""
EXA_API_KEY=""
```

### 2. Install & Start the Blender Addon
1. Zip the `addon/` folder into `blendsor.zip`.
2. Open Blender -> Edit -> Preferences -> Add-ons -> Install. Select the zip file.
3. Enable "Blendsor".
4. The addon’s HTTP receiver will start on port 9001 (see the Blendsor sidebar panel for status).

### 3. Start the Backend server
1. Change directory to the backend:
    ```bash
    cd backend
    ```
2. Setup a virtual environment and install dependencies:
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    ```
3. Run the application:
    ```bash
    uvicorn main:app --reload --port 8000
    ```

### 4. Start the Frontend
1. Change directory to the frontend:
    ```bash
    cd frontend
    ```
2. Install dependencies:
    ```bash
    npm install
    ```
3. Run the development server:
    ```bash
    npm run dev
    ```

### 5. Start Designing
Go to `http://localhost:5173` in your browser. With Blender running in the background and the backend server live, enter a prompt in the frontend composer. The agent will construct the graph and apply it to the active object in Blender instantly!
