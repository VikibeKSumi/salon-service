from fastapi import APIRouter, Request

# no login needed: this is what the public website shows
public_router = APIRouter(prefix="/public")


@public_router.get("/services")
def get_services(request: Request):
    return request.app.state.capability_service.list_services()


@public_router.get("/hours")
def get_hours(request: Request):
    return request.app.state.capability_service.list_hours()
