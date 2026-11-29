// The line above "Hi <name>" on Home. It uses the browser's clock, so it matches the customer's own time of day.

const ANYTIME = ["Welcome back", "Good to see you", "Nice to have you back"];

const MORNING = ["Good morning", "Morning! Hope you slept well", "Rise and shine"];
const AFTERNOON = ["Good afternoon", "Hope your day is going well", "Hope the sun is treating you well"];
const EVENING = ["Good evening", "Hope you had a good day", "Time to put your feet up"];
const LATE_NIGHT = ["Up late?", "Burning the midnight oil?", "The garden is fast asleep"];
const EARLY_BIRD = ["You're up early", "Early bird!", "Before the birds, even"];

const WEEKDAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

function getTimeOfDayGreetings(hour: number): string[] {
  if (hour < 4) return LATE_NIGHT;
  if (hour < 6) return EARLY_BIRD;
  if (hour < 12) return MORNING;
  if (hour < 17) return AFTERNOON;
  if (hour < 22) return EVENING;
  return LATE_NIGHT;
}

// Day-of-week lines only from 6 in the morning to 10 at night, so "Happy Saturday" never greets someone at 2 a.m.
function getDayGreetings(now: Date): string[] {
  const hour = now.getHours();
  if (hour < 6 || hour >= 22) return [];
  const day = now.getDay();
  const greetings = [`Happy ${WEEKDAY_NAMES[day]}`];
  if (day === 0 || day === 6) greetings.push("Enjoy the weekend");
  if (day === 5 && hour >= 12) greetings.push("The weekend is nearly here");
  if (day === 1 && hour < 12) greetings.push("Hope your week is off to a good start");
  return greetings;
}

export function getGreetingOptions(now: Date): string[] {
  return [...getTimeOfDayGreetings(now.getHours()), ...getDayGreetings(now), ...ANYTIME];
}

export function getGreeting(now: Date = new Date(), random: () => number = Math.random): string {
  const options = getGreetingOptions(now);
  return options[Math.floor(random() * options.length)];
}
