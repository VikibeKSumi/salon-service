from typing import Generic, TypeVar, Optional, Literal
from datetime import date, datetime, time
from pydantic import AwareDatetime, Field

from schemas.io_model_config import InputModel, OutputModel

T = TypeVar("T")


ResultCode = Literal["OK", "NOT_FOUND", "CLOSED", "SLOT_TAKEN", "INVALID_INPUT"]

class ServiceResult(OutputModel, Generic[T]):
    success: bool
    result_code: ResultCode
    payload: Optional[T] = None
    message: str = ""


# ==input schemas===
# Only GetOrCreateCustomerInput knows about Telegram: it turns a Telegram id into a customer.
# Every other action takes customer_id (customers.id), so it works for any channel.
class GetOrCreateCustomerInput(InputModel):
    telegram_id: int
    name: Optional[str] = None

class GetFreeSlotsInput(InputModel):
    service_id: int
    day: date

class CreateBookingInput(InputModel):
    customer_id: int
    service_id: int
    start_time: AwareDatetime        # must include a timezone

class MyBookingsInput(InputModel):
    customer_id: int

class CancelBookingInput(InputModel):
    customer_id: int
    booking_id: int

class RescheduleBookingInput(InputModel):
    customer_id: int
    booking_id: int
    new_start_time: AwareDatetime

class HandoffInput(InputModel):
    customer_id: int

# ---- owner edits ----
class HolidayInput(InputModel):
    date: date
    reason: Optional[str] = None

class ServiceInput(InputModel):
    name: str = Field(min_length=1)
    duration_min: int = Field(gt=0, le=600)
    price: int = Field(ge=0)

class HoursInput(InputModel):
    open_time: time
    close_time: time

class CustomerUpdateInput(InputModel):
    name: Optional[str] = None
    phone: Optional[str] = None


# ==output schemas===
class Service(OutputModel):
    id: int
    name: str
    duration_min: int
    price: int

class Customer(OutputModel):
    id: int
    telegram_id: int
    name: Optional[str] = None
    phone: Optional[str] = None

class Booking(OutputModel):
    id: int
    customer_id: int
    service_id: int
    service_name: str
    start_time: datetime
    end_time: datetime
    status: str

class OwnerBooking(OutputModel):
    # what the owner sees: the booking plus who the customer is
    id: int
    start_time: datetime
    end_time: datetime
    status: str
    service_name: str
    customer_id: int
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None

class OwnerCustomer(OutputModel):
    # what the owner sees about a customer; the Telegram id stays internal
    id: int
    name: Optional[str] = None
    phone: Optional[str] = None
    created_at: datetime

class Holiday(OutputModel):
    date: date
    reason: Optional[str] = None

class Handoff(OutputModel):
    id: int
    customer_id: int
    status: str

class OwnerHandoff(OutputModel):
    # a customer who asked for a person, plus who they are
    id: int
    status: str
    created_at: datetime
    customer_id: int
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None

class BusyInterval(OutputModel):
    start_time: datetime
    end_time: datetime

class Hours(OutputModel):
    open_time: time
    close_time: time

class WeeklyHours(OutputModel):
    weekday: int        # 0 = Monday ... 6 = Sunday; a missing day means closed
    open_time: time
    close_time: time
