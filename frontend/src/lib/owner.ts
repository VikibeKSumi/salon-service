// Owner side. Unlike api.ts, this runs in the browser, every time the page is used,
// so the owner always sees live data.

import { API_URL } from "./api";

const TOKEN_KEY = "owner_session";

export type OwnerBooking = {
  id: number;
  start_time: string; // UTC, e.g. "2026-10-31T04:00:00Z"
  end_time: string;
  status: "booked" | "cancelled" | "done";
  service_name: string;
  customer_id: number;
  customer_name: string | null;
  customer_phone: string | null;
};

// Thrown when the backend says we're not logged in (no token, or it expired).
export class NotLoggedIn extends Error {}

export const getToken = () => localStorage.getItem(TOKEN_KEY);

// Sends the login token with every owner request.
async function ownerFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { ...init.headers, Authorization: `Bearer ${getToken() ?? ""}` },
  });
  if (res.status === 401) throw new NotLoggedIn();
  if (!res.ok) throw new Error(`${path} failed with ${res.status}`);
  return res;
}

// Returns true when the email and password are right; the token is saved for later requests.
export async function login(email: string, password: string): Promise<boolean> {
  const res = await fetch(`${API_URL}/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (res.status === 401) return false;
  if (!res.ok) throw new Error(`/login failed with ${res.status}`);
  const body = await res.json();
  localStorage.setItem(TOKEN_KEY, body.session_id);
  return true;
}

export async function logout(): Promise<void> {
  try {
    await fetch(`${API_URL}/logout`, { method: "POST", headers: { Authorization: `Bearer ${getToken() ?? ""}` } });
  } finally {
    localStorage.removeItem(TOKEN_KEY);
  }
}

// GET an owner route and return its payload
async function ownerGet<T>(path: string): Promise<T> {
  const res = await ownerFetch(path);
  const body = await res.json();
  if (!body.success) throw new Error(body.message);
  return body.payload;
}

export type Service = { id: number; name: string; duration_min: number; price: number };
export type Customer = { id: number; name: string | null; phone: string | null; created_at: string };
export type Holiday = { date: string; reason: string | null };
export type Handoff = {
  id: number;
  status: "open" | "closed";
  created_at: string;
  customer_id: number;
  customer_name: string | null;
  customer_phone: string | null;
};
export type WeeklyHours = { weekday: number; open_time: string; close_time: string };

export const getBookings = () => ownerGet<OwnerBooking[]>("/owner/bookings"); // newest first
export const getServices = () => ownerGet<Service[]>("/owner/services");
export const getCustomers = () => ownerGet<Customer[]>("/owner/customers");
export const getHolidays = () => ownerGet<Holiday[]>("/owner/holidays");
export const getHours = () => ownerGet<WeeklyHours[]>("/owner/business_hours");
export const getHandoffs = () => ownerGet<Handoff[]>("/owner/handoffs"); // open first

// ---- changes ----
// Every change returns ok, or a message to show the owner (e.g. "That time isn't available").
export type Result = { ok: true } | { ok: false; message: string };

async function send(method: string, path: string, body?: unknown): Promise<Result> {
  const res = await fetch(`${API_URL}${path}`, {
    method,
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${getToken() ?? ""}` },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (res.status === 401) throw new NotLoggedIn();
  if (res.status === 422) return { ok: false, message: "Some values aren't valid. Check them and try again." };
  if (!res.ok) throw new Error(`${method} ${path} failed with ${res.status}`);
  const json = await res.json();
  return json.success ? { ok: true } : { ok: false, message: json.message };
}

// new_start_time must include the timezone, e.g. "2026-12-30T11:00:00+05:30"
export const moveBooking = (id: number, new_start_time: string) => send("POST", `/owner/bookings/${id}/reschedule`, { new_start_time });
export const cancelBooking = (id: number) => send("POST", `/owner/bookings/${id}/cancel`);

type ServiceFields = { name: string; duration_min: number; price: number };
export const addService = (s: ServiceFields) => send("POST", "/owner/services", s);
export const updateService = (id: number, s: ServiceFields) => send("PUT", `/owner/services/${id}`, s);
export const removeService = (id: number) => send("DELETE", `/owner/services/${id}`);

export const addHoliday = (date: string, reason: string) => send("POST", "/owner/holidays", { date, reason });
export const removeHoliday = (date: string) => send("DELETE", `/owner/holidays/${date}`);

// weekday: 0 = Monday ... 6 = Sunday; times like "10:00"
export const setHours = (weekday: number, open_time: string, close_time: string) =>
  send("PUT", `/owner/business_hours/${weekday}`, { open_time, close_time });
export const closeDay = (weekday: number) => send("DELETE", `/owner/business_hours/${weekday}`);

export const updateCustomer = (id: number, name: string, phone: string) => send("PUT", `/owner/customers/${id}`, { name, phone });

// hands the customer back to the bot
export const closeHandoff = (id: number) => send("POST", `/owner/handoffs/${id}/close`);
