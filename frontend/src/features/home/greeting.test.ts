import { describe, expect, it } from "vitest";
import { getGreeting, getGreetingOptions } from "./greeting";

// 2026-11-28 is a Saturday, 2026-11-30 a Monday, 2026-12-02 a Wednesday, 2026-12-04 a Friday.
function at(day: string, hour: number) {
  return new Date(`${day}T${String(hour).padStart(2, "0")}:30:00`);
}

const WRONG_TIME_WORDS: Record<string, RegExp> = {
  morning: /afternoon|evening|\blate\b|midnight|feet up|good day/i,
  afternoon: /morning|evening|\blate\b|midnight|\bearly\b|slept|\brise\b/i,
  evening: /morning|afternoon|midnight|\bearly\b|slept|\brise\b/i,
  night: /morning|afternoon|evening|happy|weekend|week|\bearly\b|slept|\brise\b/i,
};

function band(hour: number) {
  if (hour >= 6 && hour < 12) return "morning";
  if (hour >= 12 && hour < 17) return "afternoon";
  if (hour >= 17 && hour < 22) return "evening";
  return "night";
}

describe("getGreetingOptions", () => {
  it("only offers lines that fit the hour, every hour of every day", () => {
    for (const day of ["2026-11-28", "2026-11-29", "2026-11-30", "2026-12-02", "2026-12-04"]) {
      for (let hour = 0; hour < 24; hour++) {
        const options = getGreetingOptions(at(day, hour));
        const wrong = WRONG_TIME_WORDS[band(hour)];
        for (const option of options) {
          if (hour >= 4 && hour < 6 && /early/i.test(option)) continue;
          expect(option, `${day} ${hour}:30`).not.toMatch(wrong);
        }
      }
    }
  });

  it("says good morning, afternoon or evening at the right time", () => {
    expect(getGreetingOptions(at("2026-12-02", 8))).toContain("Good morning");
    expect(getGreetingOptions(at("2026-12-02", 14))).toContain("Good afternoon");
    expect(getGreetingOptions(at("2026-12-02", 19))).toContain("Good evening");
    expect(getGreetingOptions(at("2026-12-02", 23))).toContain("Up late?");
    expect(getGreetingOptions(at("2026-12-02", 5))).toContain("You're up early");
  });

  it("offers welcome back at any time", () => {
    for (let hour = 0; hour < 24; hour++) expect(getGreetingOptions(at("2026-12-02", hour))).toContain("Welcome back");
  });

  it("names the right day, and the weekend only on the weekend", () => {
    expect(getGreetingOptions(at("2026-11-28", 10))).toEqual(expect.arrayContaining(["Happy Saturday", "Enjoy the weekend"]));
    expect(getGreetingOptions(at("2026-12-02", 10))).toContain("Happy Wednesday");
    expect(getGreetingOptions(at("2026-12-02", 10))).not.toContain("Enjoy the weekend");
    expect(getGreetingOptions(at("2026-12-04", 15))).toContain("The weekend is nearly here");
    expect(getGreetingOptions(at("2026-12-04", 9))).not.toContain("The weekend is nearly here");
    expect(getGreetingOptions(at("2026-11-30", 8))).toContain("Hope your week is off to a good start");
    expect(getGreetingOptions(at("2026-11-30", 15))).not.toContain("Hope your week is off to a good start");
  });
});

describe("getGreeting", () => {
  it("picks one of the options for that time", () => {
    const now = at("2026-12-02", 8);
    const options = getGreetingOptions(now);
    expect(getGreeting(now, () => 0)).toBe(options[0]);
    expect(getGreeting(now, () => 0.999)).toBe(options[options.length - 1]);
  });
});
