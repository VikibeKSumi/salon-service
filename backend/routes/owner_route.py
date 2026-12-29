from datetime import date
from fastapi import APIRouter, Depends, Request
from pydantic import AwareDatetime
from schemas.io_model_config import InputModel
from schemas.capability_services_schema import HolidayInput, ServiceInput, HoursInput, CustomerUpdateInput
from routes.dependencies import get_current_user


owner_router = APIRouter(prefix="/owner", dependencies=[Depends(get_current_user)])

class RescheduleBody(InputModel):
    new_start_time: AwareDatetime

# booking table
@owner_router.get("/bookings")
def get_bookings(request: Request, date: date | None = None):   # ?date=2026-12-30 for one day; no date = all, newest first
    return request.app.state.capability_service.list_owner_bookings(date)

@owner_router.post("/bookings/{id}/reschedule")
def reschedule_booking(request: Request, id: int, body: RescheduleBody):
    return request.app.state.capability_service.owner_reschedule_booking(id, body.new_start_time)

@owner_router.post("/bookings/{id}/cancel")
def cancel_booking(request: Request, id: int):
    return request.app.state.capability_service.owner_cancel_booking(id)

# services table
@owner_router.get("/services")
def get_services(request: Request):
    return request.app.state.capability_service.list_services()

@owner_router.post("/services")
def add_service(request: Request, body: ServiceInput):
    return request.app.state.capability_service.add_service(body)

@owner_router.put("/services/{id}")
def update_service(request: Request, id: int, body: ServiceInput):
    return request.app.state.capability_service.update_service(id, body)

@owner_router.delete("/services/{id}")
def remove_service(request: Request, id: int):
    return request.app.state.capability_service.remove_service(id)
# customers table
@owner_router.get("/customers")
def get_customers(request: Request):
    return request.app.state.capability_service.list_customers()

@owner_router.put("/customers/{id}")
def update_customer(request: Request, id: int, body: CustomerUpdateInput):
    return request.app.state.capability_service.update_customer(id, body)

# holidays table
@owner_router.get("/holidays")
def get_holidays(request: Request):
    return request.app.state.capability_service.list_holidays()

@owner_router.post("/holidays")
def add_holiday(request: Request, body: HolidayInput):
    return request.app.state.capability_service.add_holiday(body)

@owner_router.delete("/holidays/{day}")
def remove_holiday(request: Request, day: date):
    return request.app.state.capability_service.remove_holiday(day)

# business_hours table
@owner_router.get("/business_hours")
def get_business_hours(request: Request):
    return request.app.state.capability_service.list_hours()

@owner_router.put("/business_hours/{weekday}")     # 0 = Monday ... 6 = Sunday
def set_hours(request: Request, weekday: int, body: HoursInput):
    return request.app.state.capability_service.set_hours(weekday, body)

@owner_router.delete("/business_hours/{weekday}")  # closes that day
def close_day(request: Request, weekday: int):
    return request.app.state.capability_service.close_day(weekday)

# handoff table
@owner_router.get("/handoffs")
def get_handoffs(request: Request):
    return request.app.state.capability_service.list_handoffs()

@owner_router.post("/handoffs/{id}/close")
def close_handoff(request: Request, id: int):
    return request.app.state.capability_service.close_handoff(id)

