import type { ChangeChoice } from "@/types";

export type FrequencyGroup = { frequency: ChangeChoice["frequency"]; title: string; choices: ChangeChoice[] };

export const frequencyText = (frequency: string) => (frequency === "Weekly" ? "Every week" : "Every 2 weeks");

export const monthsText = (months: number) => `${months} ${months === 1 ? "month" : "months"}`;

// The package name already ends with how often ("Standard Yard Maintenance - Weekly"), so the group heading carries the frequency
export function groupByFrequency(choices: ChangeChoice[]): FrequencyGroup[] {
  const groups: FrequencyGroup[] = [];
  for (const choice of choices) {
    let group = groups.find((item) => item.frequency === choice.frequency);
    if (!group) {
      group = { frequency: choice.frequency, title: `${frequencyText(choice.frequency)}, ${choice.visitsPerMonth} visits a month`, choices: [] };
      groups.push(group);
    }
    group.choices.push(choice);
  }
  return groups;
}

export const packageTitle = (choice: ChangeChoice) => choice.name.replace(/\s+-\s+\w+$/, "");
