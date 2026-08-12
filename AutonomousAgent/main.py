import os
import uuid
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Optional, List
from .state import Task
from .graph import agent_graph

app = FastAPI(title="Document Generation Engine", version="2.0.0")

JOB_DATABASE = {}
OUTPUT_DIRECTORY = "./generated_artifacts"
os.makedirs(OUTPUT_DIRECTORY, exist_ok=True)

class AgentRequest(BaseModel):
    request: str = Field(..., example="Create a technical design document for a distributed notification service.")

class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    message: str
    tasks: List[Task] = []
    output_file: Optional[str] = None

async def run_langgraph_agent(job_id: str, raw_request: str, output_path: str):
    initial_state = {
        "raw_request": raw_request,
        "refined_intent": "",
        "tasks": [],
        "document_data": None,
        "reflection_attempts": 0,
        "max_attempts": 3,
        "critique_logs": "",
        "status": "Queued",
        "message": "Initializing Graph Engine channels.",
        "output_filepath": output_path
    }
    
    async for event in agent_graph.astream(initial_state):
        for node_name, node_output in event.items():
            if node_output:
                for key, val in node_output.items():
                    initial_state[key] = val
                
                JOB_DATABASE[job_id]["status"] = initial_state.get("status", "Executing")
                JOB_DATABASE[job_id]["message"] = initial_state.get("message", "")
                JOB_DATABASE[job_id]["tasks"] = initial_state.get("tasks", [])
                
    if initial_state["status"] == "Completed":
        JOB_DATABASE[job_id]["output_file"] = output_path

@app.post("/agent", response_model=JobStatusResponse, status_code=202)
async def initialize_agent_pipeline(payload: AgentRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    filename = f"{job_id}_document.docx"
    full_output_path = os.path.join(OUTPUT_DIRECTORY, filename)
    
    JOB_DATABASE[job_id] = {
        "job_id": job_id,
        "status": "Queued",
        "message": "Job registered into system graph pool.",
        "tasks": [],
        "output_file": None
    }
    
    background_tasks.add_task(run_langgraph_agent, job_id, payload.request, full_output_path)
    return JOB_DATABASE[job_id]

@app.get("/agent/status/{job_id}", response_model=JobStatusResponse)
async def query_pipeline_status(job_id: str):
    if job_id not in JOB_DATABASE:
        raise HTTPException(status_code=404, detail="Job entry match key configuration missing.")
    return JOB_DATABASE[job_id]

@app.get("/agent/download/{job_id}")
async def fetch_generated_artifact(job_id: str):
    if job_id not in JOB_DATABASE or JOB_DATABASE[job_id]["status"] != "Completed":
        raise HTTPException(status_code=400, detail="Target asset execution has not reached completion state indices.")
    return FileResponse(path=JOB_DATABASE[job_id]["output_file"], filename="Generated_Document.docx")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("AutonomousAgent.main:app", host="127.0.0.1", port=8000, reload=True)