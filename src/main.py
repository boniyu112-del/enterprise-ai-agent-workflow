from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="n8n FastAPI Learning Lab")

from src.observability import RequestLoggingMiddleware
app.add_middleware(RequestLoggingMiddleware, service="backend")


class TaskRequest(BaseModel):
    task_id: str
    task_type: str
    record_count: int = Field(ge=0)
    status: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/process-task")
def process_task(task: TaskRequest):
    is_large = task.record_count > 100

    return {
        "task_id": task.task_id,
        "task_type": task.task_type,
        "record_count": task.record_count,
        "result": (
            "large_task_detected"
            if is_large
            else "small_task_detected"
        ),
        "processing_status": "ready_for_processing",
    }
