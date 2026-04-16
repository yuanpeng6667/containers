import pytest

from app.models import DocumentLevel, ProjectStatus, TaskStatus
from app.service import CTMSService


def create_seed_project(svc: CTMSService):
    return svc.create_project(
        name="肺癌III期试验",
        number="CTMS-001",
        phase="III",
        sponsor="ABC Pharma",
        indication="NSCLC",
        planned_start="2026-01-01",
        planned_end="2027-12-31",
        planned_enrollment=200,
    )


def test_project_status_and_audit_traceability():
    svc = CTMSService()
    p = create_seed_project(svc)
    svc.update_project_status(p.id, ProjectStatus.IN_PROGRESS)
    svc.update_project_status(p.id, ProjectStatus.COMPLETED)
    assert p.status_history == ["筹备中", "进行中", "已完成"]
    exported = svc.export_project_evidence_chain(p.id)
    assert exported["counts"]["logs"] >= 3


def test_task_must_belong_to_project_and_blocked_requires_reason():
    svc = CTMSService()
    with pytest.raises(ValueError):
        svc.create_task("missing", "伦理递交", "PM")

    p = create_seed_project(svc)
    t = svc.create_task(p.id, "伦理递交", "PM")
    with pytest.raises(ValueError):
        svc.update_task_status(t.id, TaskStatus.BLOCKED)

    svc.update_task_status(t.id, TaskStatus.BLOCKED, reason="伦理材料缺失")
    assert svc.tasks[t.id].block_reason == "伦理材料缺失"


def test_completed_task_cannot_reopen_without_permission():
    svc = CTMSService()
    p = create_seed_project(svc)
    t = svc.create_task(p.id, "首例入组", "CRC")
    svc.update_task_status(t.id, TaskStatus.COMPLETED)
    with pytest.raises(ValueError):
        svc.update_task_status(t.id, TaskStatus.IN_PROGRESS)


def test_task_etmf_link_and_auto_complete():
    svc = CTMSService()
    p = create_seed_project(svc)
    t = svc.create_task(p.id, "完成研究者会议归档", "CTA")
    d = svc.create_etmf_document(
        project_id=p.id,
        title="研究者会议签到表",
        doc_type="meeting",
        level=DocumentLevel.TRIAL,
        status="approved",
        version="v1",
    )
    svc.link_task_document(t.id, d.id)
    svc.complete_task_if_documents_approved(t.id)
    assert svc.tasks[t.id].status == TaskStatus.COMPLETED


def test_monitoring_report_auto_into_etmf_and_workspace_filters_project_data():
    svc = CTMSService()
    p1 = create_seed_project(svc)
    p2 = svc.create_project(
        name="乳腺癌II期试验",
        number="CTMS-002",
        phase="II",
        sponsor="XYZ Pharma",
        indication="Breast Cancer",
        planned_start="2026-02-01",
        planned_end="2028-01-01",
        planned_enrollment=120,
    )
    s1 = svc.create_site(p1.id, "北京协和", "Dr. Li")
    svc.create_site(p2.id, "上海瑞金", "Dr. Wang")
    visit = svc.create_monitoring_visit(p1.id, s1.id, "SIV", "通过")
    assert visit.report_document_id in svc.documents

    ws = svc.project_dashboard(p1.id)
    assert all(task["project_id"] == p1.id for task in ws["tasks"]["list"])
    assert all(doc["project_id"] == p1.id for doc in ws["etmf"])
