// Month maths for the schedule calendar. A month is "YYYY-MM", a day is "YYYY-MM-DD". Weeks start on Monday.

export interface CalendarCell {
  iso: string;
  day: number;
}

const pad = (value: number) => String(value).padStart(2, "0");

export const toMonth = (year: number, monthIndex: number) => `${year}-${pad(monthIndex + 1)}`;

export function getToday(now = new Date()): string {
  return `${toMonth(now.getFullYear(), now.getMonth())}-${pad(now.getDate())}`;
}

export const getMonthOf = (isoDate: string) => isoDate.slice(0, 7);

function parseMonth(month: string): [number, number] {
  const [year, monthNumber] = month.split("-").map(Number);
  return [year, monthNumber - 1];
}

export function addMonths(month: string, count: number): string {
  const [year, monthIndex] = parseMonth(month);
  const date = new Date(year, monthIndex + count, 1);
  return toMonth(date.getFullYear(), date.getMonth());
}

// "YYYY-MM" strings sort by date, so plain comparison is enough
export function clampMonth(month: string, first: string, last: string): string {
  if (month < first) return first;
  if (month > last) return last;
  return month;
}

export function isMonth(value: unknown): value is string {
  return typeof value === "string" && /^\d{4}-(0[1-9]|1[0-2])$/.test(value);
}

export function getMonthLabel(month: string): string {
  const [year, monthIndex] = parseMonth(month);
  return new Date(year, monthIndex, 1).toLocaleDateString("en-ZA", { month: "long", year: "numeric" });
}

// Blank cells (null) before day 1 put it under its weekday. Monday is column one.
export function getMonthGrid(month: string): (CalendarCell | null)[] {
  const [year, monthIndex] = parseMonth(month);
  const daysInMonth = new Date(year, monthIndex + 1, 0).getDate();
  const leadingBlanks = (new Date(year, monthIndex, 1).getDay() + 6) % 7;
  const days = Array.from({ length: daysInMonth }, (_, index) => ({
    iso: `${month}-${pad(index + 1)}`,
    day: index + 1,
  }));
  return [...Array<null>(leadingBlanks).fill(null), ...days];
}

// The years between two months, newest first, for the year picker
export function getYears(first: string, last: string): number[] {
  const [firstYear] = parseMonth(first);
  const [lastYear] = parseMonth(last);
  return Array.from({ length: lastYear - firstYear + 1 }, (_, index) => lastYear - index);
}

// The months of one year that fall between first and last, for the month picker
export function getMonthsInYear(year: number, first: string, last: string): string[] {
  return Array.from({ length: 12 }, (_, index) => toMonth(year, index)).filter((month) => month >= first && month <= last);
}

export interface ClosureRange {
  from: string;
  to: string;
}

// ISO dates sort by date, so plain comparison is enough
export const isInClosure = (iso: string, closures: ClosureRange[]) => closures.some((range) => iso >= range.from && iso <= range.to);

// The closures that touch a month, for the note under the calendar
export function getClosuresInMonth(month: string, closures: ClosureRange[]): ClosureRange[] {
  return closures.filter((range) => range.from.slice(0, 7) <= month && range.to.slice(0, 7) >= month);
}

// "3 August to 28 August"
export function getClosureText(range: ClosureRange): string {
  const format = (iso: string) => new Date(`${iso}T00:00:00`).toLocaleDateString("en-ZA", { day: "numeric", month: "long" });
  return `${format(range.from)} to ${format(range.to)}`;
}
