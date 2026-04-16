from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Optional


class ProjectStatus(str, Enum):
    PREPARING = "筹备中"
    IN_PROGRESS = "进行中"
    COMPLETED = "已完成"
    ARCHIVED = "已归档"


class TaskStatus(str, Enum):
    NOT_STARTED = "未开始"
    IN_PROGRESS = "进行中"
    BLOCKED = "阻塞"
    DELAYED = "延期"
    COMPLETED = "已完成"


class DocumentLevel(str, Enum):
    TRIAL = "trial"
    SITE = "site"


@dataclass
class AuditLog:
    id: str
    project_id: str
    entity_type: str
    entity_id: str
    action: str
    detail: str
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Project:
    id: str
    name: str
    number: str
    phase: str
    sponsor: str
    indication: str
    planned_start: str
    planned_end: str
    planned_enrollment: int
    status: ProjectStatus = ProjectStatus.PREPARING
    status_history: List[str] = field(default_factory=list)


@dataclass
class Task:
    id: str
    project_id: str
    title: str
    owner: str
    status: TaskStatus = TaskStatus.NOT_STARTED
    block_reason: Optional[str] = None
    delay_reason: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)
    document_ids: List[str] = field(default_factory=list)


@dataclass
class ETMFDocument:
    id: str
    project_id: str
    title: str
    doc_type: str
    level: DocumentLevel
    status: str
    version: str
    site_id: Optional[str] = None


@dataclass
class StudySite:
    id: str
    project_id: str
    name: str
    principal_investigator: str


@dataclass
class MonitoringVisit:
    id: str
    project_id: str
    site_id: str
    visit_type: str
    result: str
    report_document_id: Optional[str] = None


@dataclass
class RiskRecord:
    id: str
    project_id: str
    title: str
    severity: str
    linked_task_ids: List[str] = field(default_factory=list)
    linked_document_ids: List[str] = field(default_factory=list)
    capa: Optional[str] = None


@dataclass
class FinanceRecord:
    id: str
    project_id: str
    category: str
    amount: float
    document_id: str
