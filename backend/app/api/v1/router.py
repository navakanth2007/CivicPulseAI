from fastapi import APIRouter

from app.api.v1 import ai, auth, complaints, dashboard, departments, notifications, officers, rag, sla, users

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(departments.router)
api_router.include_router(complaints.router)
api_router.include_router(ai.router)
api_router.include_router(officers.router)
api_router.include_router(sla.router)
api_router.include_router(rag.router)
api_router.include_router(dashboard.router)
api_router.include_router(notifications.router)
