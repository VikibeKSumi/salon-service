// Reads the salon's data from the backend. This runs at build time, so the
// built pages show the database as it was when the site was last built.

// Your backend running locally. PUBLIC_API_URL (in .env.production) points it at the cloud.
// PUBLIC_ means the browser can read it too; the owner pages need that.
export const API_URL = import.meta.env.PUBLIC_API_URL ?? "http://127.0.0.1:8000";

type ServiceResult<T> = { success: boolean; result_code: string; payload: T | null; message: string };

export type Service = { id: number; name: string; duration_min: number; price: number };
type WeeklyHours = { weekday: number; open_time: string; close_time: string };
export type HoursRow = { days: string; time: string };

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${API_URL}${path}`);
  if (!res.ok) throw new Error(`GET ${path} failed with ${res.status}. Is the backend running at ${API_URL}?`);
  const body = (await res.json()) as ServiceResult<T>;
  if (!body.success || body.payload === null) throw new Error(`GET ${path}: ${body.result_code} ${body.message}`);
  return body.payload;
}

export const getServices = () => get<Service[]>("/public/services");

const DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

// "17:30:00" -> "5:30 pm", "10:00:00" -> "10 am"
function formatTime(t: string): string {
  const [h, m] = t.split(":").map(Number);
  const suffix = h < 12 ? "am" : "pm";
  const hour12 = h % 12 === 0 ? 12 : h % 12;
  return m === 0 ? `${hour12} ${suffix}` : `${hour12}:${String(m).padStart(2, "0")} ${suffix}`;
}

// Turns one row per weekday into "Monday to Friday: 10 am to 7 pm" style rows,
// joining days next to each other that share the same hours. A missing day is closed.
export async function getHours(): Promise<HoursRow[]> {
  const rows = await get<WeeklyHours[]>("/public/hours");
  const byDay = new Map(rows.map((r) => [r.weekday, `${formatTime(r.open_time)} to ${formatTime(r.close_time)}`]));

  const groups: { first: number; last: number; time: string }[] = [];
  for (let day = 0; day < 7; day++) {
    const time = byDay.get(day) ?? "Closed";
    const prev = groups.at(-1);
    if (prev && prev.time === time) prev.last = day;
    else groups.push({ first: day, last: day, time });
  }

  return groups.map((g) => ({
    days: g.first === g.last ? DAY_NAMES[g.first] : `${DAY_NAMES[g.first]} to ${DAY_NAMES[g.last]}`,
    time: g.time,
  }));
}
