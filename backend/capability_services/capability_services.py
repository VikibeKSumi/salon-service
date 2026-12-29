from capability_services.repository.postgres_repository import PostgresRepository
from schemas.capability_services_schema import (
    ServiceResult, Service, Customer, Booking, OwnerBooking, OwnerCustomer, Holiday, Handoff, OwnerHandoff, WeeklyHours,
    GetOrCreateCustomerInput, GetFreeSlotsInput, CreateBookingInput, MyBookingsInput,
    CancelBookingInput, RescheduleBookingInput, HandoffInput,
    HolidayInput, ServiceInput, HoursInput, CustomerUpdateInput,
)
from psycopg.errors import ExclusionViolation, ForeignKeyViolation
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Kolkata")
STEP = timedelta(minutes=15)


class CapabilityService:
    def __init__(self, repo: PostgresRepository):
        self.repo = repo

    # ==services===
    def list_services(self) -> ServiceResult[list[Service]]:
        services = self.repo.list_services()
        if not services:
            return ServiceResult(success=False, result_code="NOT_FOUND", message="No services available")
        return ServiceResult(success=True, result_code="OK", payload=services)

    def list_hours(self) -> ServiceResult[list[WeeklyHours]]:
        # an empty list is valid: it means the salon has no opening hours set
        return ServiceResult(success=True, result_code="OK", payload=self.repo.list_hours())

    # ==customers===
    def get_or_create_customer(self, request: GetOrCreateCustomerInput) -> ServiceResult[Customer]:
        customer = self.repo.upsert_customer(request.telegram_id, request.name)
        return ServiceResult(success=True, result_code="OK", payload=customer)

    # ==slots===
    def get_free_slots(self, request: GetFreeSlotsInput) -> ServiceResult[list[datetime]]:
        return self._free_slots(request)

    def _free_slots(self, request: GetFreeSlotsInput, exclude_booking_id: int | None = None) -> ServiceResult[list[datetime]]:
        # exclude_booking_id: when rescheduling, the booking's own current time doesn't count as busy
        service = self.repo.get_service(request.service_id)
        if service is None:
            return ServiceResult(success=False, result_code="NOT_FOUND", message="Service not found")

        hours = self.repo.get_hours(request.day.weekday())
        if hours is None or self.repo.is_holiday(request.day):
            return ServiceResult(success=True, result_code="CLOSED", payload=[], message="Closed that day")

        open_at = datetime.combine(request.day, hours.open_time, tzinfo=TZ)
        close_at = datetime.combine(request.day, hours.close_time, tzinfo=TZ)
        duration = timedelta(minutes=service.duration_min)
        busy = self.repo.get_busy(open_at, close_at, exclude_booking_id)
        now = datetime.now(TZ)

        slots = []
        start = open_at
        while start + duration <= close_at:
            end = start + duration
            overlaps = any(start < b.end_time and end > b.start_time for b in busy)
            if start > now and not overlaps:
                slots.append(start)
            start += STEP
        return ServiceResult(success=True, result_code="OK", payload=slots)

    def _check_slot(self, service_id: int, start: datetime, exclude_booking_id: int | None = None) -> ServiceResult | None:
        """Return a failed result if `start` isn't a free slot, else None."""
        day = start.astimezone(TZ).date()
        free = self._free_slots(GetFreeSlotsInput(service_id=service_id, day=day), exclude_booking_id)
        if not free.success:
            return ServiceResult(success=False, result_code=free.result_code, message=free.message)
        if free.result_code == "CLOSED":
            return ServiceResult(success=False, result_code="CLOSED", message=free.message)
        if start not in free.payload:
            return ServiceResult(success=False, result_code="SLOT_TAKEN", message="That time isn't available")
        return None

    # ==bookings===
    # customer_id comes from our own code (the channel adapter), never from the user, so it's trusted here.
    def create_booking(self, request: CreateBookingInput) -> ServiceResult[Booking]:
        failed = self._check_slot(request.service_id, request.start_time)
        if failed:
            return failed

        service = self.repo.get_service(request.service_id)
        end = request.start_time + timedelta(minutes=service.duration_min)
        try:
            booking = self.repo.insert_booking(request.customer_id, service.id, request.start_time, end)
        except ExclusionViolation:
            return ServiceResult(success=False, result_code="SLOT_TAKEN", message="Someone just booked that time")
        return ServiceResult(success=True, result_code="OK", payload=booking)

    def my_bookings(self, request: MyBookingsInput) -> ServiceResult[list[Booking]]:
        return ServiceResult(success=True, result_code="OK", payload=self.repo.get_upcoming_bookings(request.customer_id))

    def cancel_booking(self, request: CancelBookingInput) -> ServiceResult[Booking]:
        booking = self.repo.cancel_booking(request.booking_id, request.customer_id)
        if booking is None:
            return ServiceResult(success=False, result_code="NOT_FOUND", message="No upcoming booking with that id")
        return ServiceResult(success=True, result_code="OK", payload=booking)

    def reschedule_booking(self, request: RescheduleBookingInput) -> ServiceResult[Booking]:
        return self._move(request.booking_id, request.customer_id, request.new_start_time)

    # customer_id=None is the owner, who can move anyone's booking
    def _move(self, booking_id: int, customer_id: int | None, new_start: datetime) -> ServiceResult[Booking]:
        current = self.repo.get_upcoming_booking(booking_id, customer_id)
        if current is None:
            return ServiceResult(success=False, result_code="NOT_FOUND", message="No upcoming booking with that id")
        if new_start == current.start_time:
            return ServiceResult(success=False, result_code="INVALID_INPUT", message="That's already the booked time")

        failed = self._check_slot(current.service_id, new_start, exclude_booking_id=current.id)
        if failed:
            return failed

        duration = current.end_time - current.start_time
        try:
            booking = self.repo.move_booking(current.id, customer_id, new_start, new_start + duration)
        except ExclusionViolation:
            return ServiceResult(success=False, result_code="SLOT_TAKEN", message="Someone just booked that time")
        if booking is None:
            return ServiceResult(success=False, result_code="NOT_FOUND", message="No upcoming booking with that id")
        return ServiceResult(success=True, result_code="OK", payload=booking)

    # ==owner===
    def owner_reschedule_booking(self, booking_id: int, new_start: datetime) -> ServiceResult[Booking]:
        return self._move(booking_id, None, new_start)

    def owner_cancel_booking(self, booking_id: int) -> ServiceResult[Booking]:
        booking = self.repo.cancel_booking(booking_id, customer_id=None)
        if booking is None:
            return ServiceResult(success=False, result_code="NOT_FOUND", message="No upcoming booking with that id")
        return ServiceResult(success=True, result_code="OK", payload=booking)

    def list_owner_bookings(self, day: date | None = None) -> ServiceResult[list[OwnerBooking]]:
        # no day: every booking. With a day: just that day, midnight to midnight in Indian time
        if day is None:
            return ServiceResult(success=True, result_code="OK", payload=self.repo.list_owner_bookings())
        start = datetime.combine(day, time.min, tzinfo=TZ)
        return ServiceResult(success=True, result_code="OK", payload=self.repo.list_owner_bookings(start, start + timedelta(days=1)))

    def list_customers(self) -> ServiceResult[list[OwnerCustomer]]:
        return ServiceResult(success=True, result_code="OK", payload=self.repo.list_customers())

    def list_holidays(self) -> ServiceResult[list[Holiday]]:
        return ServiceResult(success=True, result_code="OK", payload=self.repo.list_holidays())

    def add_holiday(self, request: HolidayInput) -> ServiceResult[Holiday]:
        # don't close a day that still has customers booked
        start = datetime.combine(request.date, time.min, tzinfo=TZ)
        booked = self.repo.count_booked_between(start, start + timedelta(days=1))
        if booked:
            return ServiceResult(success=False, result_code="INVALID_INPUT",
                                 message=f"{booked} booking(s) on that day. Move or cancel them first.")
        holiday = self.repo.add_holiday(request.date, request.reason or None)
        if holiday is None:
            return ServiceResult(success=False, result_code="INVALID_INPUT", message="That day is already a holiday")
        return ServiceResult(success=True, result_code="OK", payload=holiday)

    def remove_holiday(self, day: date) -> ServiceResult[None]:
        if not self.repo.delete_holiday(day):
            return ServiceResult(success=False, result_code="NOT_FOUND", message="That day isn't a holiday")
        return ServiceResult(success=True, result_code="OK")

    def add_service(self, request: ServiceInput) -> ServiceResult[Service]:
        return ServiceResult(success=True, result_code="OK",
                             payload=self.repo.insert_service(request.name, request.duration_min, request.price))

    # existing bookings keep their old times; only new bookings use the new duration
    def update_service(self, service_id: int, request: ServiceInput) -> ServiceResult[Service]:
        service = self.repo.update_service(service_id, request.name, request.duration_min, request.price)
        if service is None:
            return ServiceResult(success=False, result_code="NOT_FOUND", message="No service with that id")
        return ServiceResult(success=True, result_code="OK", payload=service)

    def remove_service(self, service_id: int) -> ServiceResult[None]:
        try:
            deleted = self.repo.delete_service(service_id)
        except ForeignKeyViolation:
            return ServiceResult(success=False, result_code="INVALID_INPUT",
                                 message="This service has bookings, so it can't be removed. Edit it instead.")
        if not deleted:
            return ServiceResult(success=False, result_code="NOT_FOUND", message="No service with that id")
        return ServiceResult(success=True, result_code="OK")

    def set_hours(self, weekday: int, request: HoursInput) -> ServiceResult[WeeklyHours]:
        if not 0 <= weekday <= 6:
            return ServiceResult(success=False, result_code="INVALID_INPUT", message="Weekday must be 0 (Monday) to 6 (Sunday)")
        if request.open_time >= request.close_time:
            return ServiceResult(success=False, result_code="INVALID_INPUT", message="Opening time must be before closing time")
        return ServiceResult(success=True, result_code="OK",
                             payload=self.repo.set_hours(weekday, request.open_time, request.close_time))

    def close_day(self, weekday: int) -> ServiceResult[None]:
        if not self.repo.delete_hours(weekday):
            return ServiceResult(success=False, result_code="NOT_FOUND", message="That day is already closed")
        return ServiceResult(success=True, result_code="OK")

    def update_customer(self, customer_id: int, request: CustomerUpdateInput) -> ServiceResult[OwnerCustomer]:
        # an empty box means "no value"
        customer = self.repo.update_customer(customer_id, request.name or None, request.phone or None)
        if customer is None:
            return ServiceResult(success=False, result_code="NOT_FOUND", message="No customer with that id")
        return ServiceResult(success=True, result_code="OK", payload=customer)

    # ==handoffs===
    def open_handoff(self, request: HandoffInput) -> ServiceResult[Handoff]:
        return ServiceResult(success=True, result_code="OK", payload=self.repo.open_handoff(request.customer_id))

    def is_handoff_active(self, request: HandoffInput) -> ServiceResult[bool]:
        return ServiceResult(success=True, result_code="OK", payload=self.repo.has_open_handoff(request.customer_id))

    def list_handoffs(self) -> ServiceResult[list[OwnerHandoff]]:
        return ServiceResult(success=True, result_code="OK", payload=self.repo.list_handoffs())

    # closing hands the customer back to the bot: it starts replying to them again
    def close_handoff(self, handoff_id: int) -> ServiceResult[Handoff]:
        handoff = self.repo.close_handoff(handoff_id)
        if handoff is None:
            return ServiceResult(success=False, result_code="NOT_FOUND", message="No open handoff with that id")
        return ServiceResult(success=True, result_code="OK", payload=handoff)
