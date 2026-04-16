from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .models import DocumentLevel, ProjectStatus, TaskStatus
from .service import CTMSService

app = FastAPI(title="CTMS Advanced Demo")
svc = CTMSService()


class ProjectCreate(BaseModel):
    name: str
    number: str
    phase: str
    sponsor: str
    indication: str
    planned_start: str
    planned_end: str
    planned_enrollment: int


class TaskCreate(BaseModel):
    project_id: str
    title: str
    owner: str
    dependencies: list[str] = []


class TaskStatusUpdate(BaseModel):
    status: TaskStatus
    reason: str | None = None
    allow_reopen: bool = False


class DocumentCreate(BaseModel):
    project_id: str
    title: str
    doc_type: str
    level: DocumentLevel
    status: str
    version: str
    site_id: str | None = None


@app.post("/projects")
def create_project(payload: ProjectCreate):
    return svc.create_project(**payload.model_dump())


@app.patch("/projects/{project_id}/status")
def patch_project_status(project_id: str, status: ProjectStatus):
    return svc.update_project_status(project_id, status)


@app.get("/projects/{project_id}/workspace")
def project_workspace(project_id: str):
    return svc.project_dashboard(project_id)


@app.post("/tasks")
def create_task(payload: TaskCreate):
    try:
        return svc.create_task(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.patch("/tasks/{task_id}/status")
def patch_task_status(task_id: str, payload: TaskStatusUpdate):
    try:
        return svc.update_task_status(task_id, payload.status, payload.reason, payload.allow_reopen)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/tasks/{task_id}/project-tasks")
def get_project_tasks(task_id: str):
    task = svc.tasks[task_id]
    return svc.project_task_collection(task.project_id, task_id)


@app.post("/documents")
def create_document(payload: DocumentCreate):
    try:
        return svc.create_etmf_document(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/documents/{doc_id}/project-documents")
def get_project_documents(doc_id: str):
    doc = svc.documents[doc_id]
    return svc.project_document_collection(doc.project_id, doc_id)


@app.get("/projects/{project_id}/evidence-export")
def evidence_export(project_id: str):
    return svc.export_project_evidence_chain(project_id)
