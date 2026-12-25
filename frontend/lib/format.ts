const integer = new Intl.NumberFormat("it-IT", { useGrouping: "always" });
const percent = new Intl.NumberFormat("it-IT", { style: "percent", maximumFractionDigits: 1 });
const decimal = new Intl.NumberFormat("it-IT", { maximumFractionDigits: 1, useGrouping: "always" });
// Source timestamps carry no timezone; they are shown exactly as recorded.
const day = new Intl.DateTimeFormat("it-IT", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const dayTime = new Intl.DateTimeFormat("it-IT", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "UTC" });
const month = new Intl.DateTimeFormat("it-IT", { month: "short", year: "2-digit", timeZone: "UTC" });

const asUtc = (value: string) => new Date(value.length === 10 ? `${value}T00:00:00Z` : `${value}Z`);

export const fmt = {
  int: (value: number | null | undefined) => (value == null ? "n.d." : integer.format(value)),
  pct: (value: number | null | undefined) => (value == null ? "n.d." : percent.format(value)),
  num: (value: number | null | undefined) => (value == null ? "n.d." : decimal.format(value)),
  mb: (bytes: number | null | undefined) =>
    bytes == null ? "n.d." : bytes < 100_000 ? `${integer.format(Math.ceil(bytes / 1000))} kB` : `${decimal.format(bytes / 1_000_000)} MB`,
  date: (value: string | null | undefined) => (value ? day.format(asUtc(value)) : "n.d."),
  dateTime: (value: string) => dayTime.format(asUtc(value)),
  month: (value: string) => month.format(asUtc(value)),
};

export function monthBounds(isoMonth: string): { date_from: string; date_to: string } {
  const [year, m] = isoMonth.split("-").map(Number);
  const last = new Date(Date.UTC(year, m, 0)).getUTCDate();
  const prefix = isoMonth.slice(0, 7);
  return { date_from: `${prefix}-01`, date_to: `${prefix}-${String(last).padStart(2, "0")}` };
}
