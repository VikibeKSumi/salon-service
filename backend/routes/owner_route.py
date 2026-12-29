from datetime import date
from fastapi import APIRouter, Depends, Request
from pydantic import AwareDatetime
from schemas.io_model_config import InputModel
from routes.dependencies import get_current_user


owner_router = APIRouter(prefix="/owner", dependencies=[Depends(get_current_user)])

class RescheduleBody(InputModel):
    new_start_time: AwareDatetime

# booking table
@owner_router.get("/bookings")
def get_bookings(request: Request, date: date | None = None):   # ?date=2026-12-30 for one day; no date = all, newest first
    return request.app.state.capability_service.list_owner_bookings(date)

@owner_router.post("/bookings/{id}/cancel")
def cancel_booking(request: Request, id: int):
    return request.app.state.capability_service.owner_cancel_booking(id)

# services table
@owner_router.get("/services")
def get_services(request: Request):
    return request.app.state.capability_service.list_services()
# customers table
@owner_router.get("/customers")
def get_customers(request: Request):
    return request.app.state.capability_service.list_customers()

# holidays table
@owner_router.get("/holidays")
def get_holidays(request: Request):
    return request.app.state.capability_service.list_holidays()

# business_hours table
@owner_router.get("/business_hours")
def get_business_hours(request: Request):
    return request.app.state.capability_service.list_hours()

# handoff table
@owner_router.get("/handoffs")
def get_handoffs(request: Request):
    return request.app.state.capability_service.list_handoffs()

@owner_router.post("/handoffs/{id}/close")
def close_handoff(request: Request, id: int):
    return request.app.state.capability_service.close_handoff(id)

