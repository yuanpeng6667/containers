from __future__ import annotations

from dataclasses import asdict
from typing import Dict, List
from uuid import uuid4

from .models import (
    AuditLog,
    DocumentLevel,
    ETMFDocument,
    FinanceRecord,
    MonitoringVisit,
    Project,
    ProjectStatus,
    RiskRecord,
    StudySite,
    Task,
    TaskStatus,
)


class CTMSService:
    def __init__(self) -> None:
        self.projects: Dict[str, Project] = {}
        self.tasks: Dict[str, Task] = {}
        self.documents: Dict[str, ETMFDocument] = {}
        self.sites: Dict[str, StudySite] = {}
        self.visits: Dict[str, MonitoringVisit] = {}
        self.risks: Dict[str, RiskRecord] = {}
        self.finances: Dict[str, FinanceRecord] = {}
        self.audit_logs: List[AuditLog] = []

    def _new_id(self, prefix: str) -> str:
        return f"{prefix}_{uuid4().hex[:8]}"

    def _log(self, project_id: str, entity_type: str, entity_id: str, action: str, detail: str) -> None:
        self.audit_logs.append(
            AuditLog(
                id=self._new_id("audit"),
                project_id=project_id,
                entity_type=entity_type,
                entity_id=entity_id,
                action=action,
                detail=detail,
            )
        )

    def create_project(self, **payload: str | int) -> Project:
        project = Project(id=self._new_id("proj"), **payload)
        project.status_history.append(project.status.value)
        self.projects[project.id] = project
        self._log(project.id, "project", project.id, "create", "创建项目")
        return project

    def update_project_status(self, project_id: str, status: ProjectStatus) -> Project:
        project = self.projects[project_id]
        project.status = status
        project.status_history.append(status.value)
        self._log(project.id, "project", project.id, "status_change", f"项目状态切换为 {status.value}")
        return project

    def create_task(self, project_id: str, title: str, owner: str, dependencies: List[str] | None = None) -> Task:
        if project_id not in self.projects:
            raise ValueError("任务必须归属有效项目")
        dependencies = dependencies or []
        task = Task(
            id=self._new_id("task"),
            project_id=project_id,
            title=title,
            owner=owner,
            dependencies=dependencies,
        )
        self.tasks[task.id] = task
        self._log(project_id, "task", task.id, "create", "创建任务")
        return task

    def update_task_status(
        self,
        task_id: str,
        status: TaskStatus,
        reason: str | None = None,
        allow_reopen: bool = False,
    ) -> Task:
        task = self.tasks[task_id]
        if task.status == TaskStatus.COMPLETED and status != TaskStatus.COMPLETED and not allow_reopen:
            raise ValueError("已完成任务不能回退")
        if status in {TaskStatus.BLOCKED, TaskStatus.DELAYED} and not reason:
            raise ValueError("阻塞或延期必须填写原因")
        task.status = status
        if status == TaskStatus.BLOCKED:
            task.block_reason = reason
        if status == TaskStatus.DELAYED:
            task.delay_reason = reason
            self._log(task.project_id, "risk", task.id, "risk_alert", "关键任务延期触发风险提示")
        self._log(task.project_id, "task", task.id, "status_change", f"任务状态切换为 {status.value}")
        return task

    def create_etmf_document(
        self,
        project_id: str,
        title: str,
        doc_type: str,
        level: DocumentLevel,
        status: str,
        version: str,
        site_id: str | None = None,
    ) -> ETMFDocument:
        if project_id not in self.projects:
            raise ValueError("文档必须归属有效项目")
        doc = ETMFDocument(
            id=self._new_id("doc"),
            project_id=project_id,
            title=title,
            doc_type=doc_type,
            level=level,
            status=status,
            version=version,
            site_id=site_id,
        )
        self.documents[doc.id] = doc
        self._log(project_id, "document", doc.id, "create", "创建eTMF文档")
        return doc

    def link_task_document(self, task_id: str, document_id: str) -> Task:
        task = self.tasks[task_id]
        doc = self.documents[document_id]
        if task.project_id != doc.project_id:
            raise ValueError("任务与文档必须归属同一项目")
        if document_id not in task.document_ids:
            task.document_ids.append(document_id)
        self._log(task.project_id, "task", task.id, "link_document", f"关联文档 {document_id}")
        return task

    def complete_task_if_documents_approved(self, task_id: str) -> Task:
        task = self.tasks[task_id]
        if task.document_ids and all(self.documents[doc_id].status == "approved" for doc_id in task.document_ids):
            task.status = TaskStatus.COMPLETED
            self._log(task.project_id, "task", task.id, "auto_complete", "文档审批完成自动触发任务完成")
        return task

    def create_site(self, project_id: str, name: str, principal_investigator: str) -> StudySite:
        site = StudySite(
            id=self._new_id("site"),
            project_id=project_id,
            name=name,
            principal_investigator=principal_investigator,
        )
        self.sites[site.id] = site
        self._log(project_id, "site", site.id, "create", "创建中心")
        return site

    def create_monitoring_visit(self, project_id: str, site_id: str, visit_type: str, result: str) -> MonitoringVisit:
        visit = MonitoringVisit(
            id=self._new_id("visit"),
            project_id=project_id,
            site_id=site_id,
            visit_type=visit_type,
            result=result,
        )
        report = self.create_etmf_document(
            project_id=project_id,
            title=f"{visit_type}监查报告",
            doc_type="monitoring_report",
            level=DocumentLevel.SITE,
            status="draft",
            version="v1",
            site_id=site_id,
        )
        visit.report_document_id = report.id
        self.visits[visit.id] = visit
        self._log(project_id, "monitoring", visit.id, "create", "创建访视并自动生成监查报告入eTMF")
        return visit

    def create_risk(self, project_id: str, title: str, severity: str, task_ids: List[str], document_ids: List[str], capa: str) -> RiskRecord:
        risk = RiskRecord(
            id=self._new_id("risk"),
            project_id=project_id,
            title=title,
            severity=severity,
            linked_task_ids=task_ids,
            linked_document_ids=document_ids,
            capa=capa,
        )
        self.risks[risk.id] = risk
        self._log(project_id, "risk", risk.id, "create", "创建风险与CAPA")
        return risk

    def create_finance_record(self, project_id: str, category: str, amount: float, document_id: str) -> FinanceRecord:
        record = FinanceRecord(
            id=self._new_id("finance"),
            project_id=project_id,
            category=category,
            amount=amount,
            document_id=document_id,
        )
        self.finances[record.id] = record
        self._log(project_id, "finance", record.id, "create", "创建财务记录并关联eTMF文档")
        return record

    def project_dashboard(self, project_id: str) -> dict:
        project = self.projects[project_id]
        project_tasks = [t for t in self.tasks.values() if t.project_id == project_id]
        project_docs = [d for d in self.documents.values() if d.project_id == project_id]
        project_sites = [s for s in self.sites.values() if s.project_id == project_id]
        project_risks = [r for r in self.risks.values() if r.project_id == project_id]
        project_finance = [f for f in self.finances.values() if f.project_id == project_id]

        return {
            "overview": asdict(project),
            "tasks": {
                "list": [asdict(t) for t in project_tasks],
                "kanban": {
                    status.value: [asdict(t) for t in project_tasks if t.status == status]
                    for status in TaskStatus
                },
                "gantt": [
                    {"task_id": t.id, "title": t.title, "dependencies": t.dependencies}
                    for t in project_tasks
                ],
            },
            "centers": [asdict(s) for s in project_sites],
            "monitoring": [asdict(v) for v in self.visits.values() if v.project_id == project_id],
            "etmf": [asdict(d) for d in project_docs],
            "finance": [asdict(f) for f in project_finance],
            "risk_quality": [asdict(r) for r in project_risks],
        }

    def project_task_collection(self, project_id: str, current_task_id: str | None = None) -> dict:
        tasks = [asdict(t) for t in self.tasks.values() if t.project_id == project_id]
        return {"project_id": project_id, "current_task_id": current_task_id, "tasks": tasks}

    def project_document_collection(self, project_id: str, current_doc_id: str | None = None) -> dict:
        docs = [asdict(d) for d in self.documents.values() if d.project_id == project_id]
        return {"project_id": project_id, "current_document_id": current_doc_id, "documents": docs}

    def center_workspace(self, project_id: str, site_id: str) -> dict:
        tasks = [asdict(t) for t in self.tasks.values() if t.project_id == project_id]
        docs = [asdict(d) for d in self.documents.values() if d.project_id == project_id and d.site_id == site_id]
        return {"project_id": project_id, "site_id": site_id, "tasks": tasks, "documents": docs}

    def export_project_evidence_chain(self, project_id: str) -> dict:
        logs = [asdict(log) for log in self.audit_logs if log.project_id == project_id]
        return {"project_id": project_id, "audit_logs": logs, "counts": {"logs": len(logs)}}
