from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_db, require_role
from app.core.exceptions import ConflictError
from app.core.logging import get_logger
from app.models.complaint_category import ComplaintCategory
from app.models.department import Department
from app.models.enums import RoleName
from app.models.user import User
from app.models.ward import Ward
from app.schemas.department import ComplaintCategoryOut, DepartmentCreate, DepartmentOut, WardOut
from app.services.audit_service import write_audit_log

logger = get_logger(__name__)
router = APIRouter(tags=["reference-data"])


@router.get("/departments", response_model=List[DepartmentOut])
def list_departments(db: Session = Depends(get_db)):
    return db.execute(select(Department).order_by(Department.name)).scalars().all()


@router.post("/departments", response_model=DepartmentOut, status_code=201)
def create_department(
    payload: DepartmentCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(RoleName.GOVERNMENT_ADMIN, RoleName.SUPER_ADMIN)),
):
    code = payload.code.strip().upper()
    existing = db.execute(select(Department).where(Department.code == code)).scalar_one_or_none()
    if existing is not None:
        raise ConflictError("A department with this code already exists.")

    department = Department(
        name=payload.name.strip(),
        code=code,
        description=payload.description,
        keywords=payload.keywords,
        default_sla_hours=payload.default_sla_hours,
    )
    db.add(department)
    db.flush()

    try:
        write_audit_log(db, admin.id, "department_created", "department", department.id, {"code": code})
    except Exception:
        logger.exception("Audit log write failed for department creation on %s (non-fatal).", department.id)

    db.commit()
    db.refresh(department)
    return department


@router.get("/wards", response_model=List[WardOut])
def list_wards(db: Session = Depends(get_db)):
    return db.execute(select(Ward).order_by(Ward.name)).scalars().all()


@router.get("/categories", response_model=List[ComplaintCategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return db.execute(select(ComplaintCategory).order_by(ComplaintCategory.name)).scalars().all()
