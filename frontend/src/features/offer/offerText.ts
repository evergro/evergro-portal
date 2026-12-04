// Words that only say it is a deal; what is left names the reward ("first cut", "15%")
const DEAL_WORDS = new Set(["free", "off", "your", "the", "a", "on", "us"]);

const getWords = (text: string) => text.toLowerCase().match(/[a-z0-9%]+/g) ?? [];

// The reward pill repeats a headline that already names the reward: "First cut free" under "Your first cut is on us"
// (spec 040). Then the page shows it once, in the headline.
export function isRewardInHeadline(headline: string | null | undefined, reward: string | null | undefined): boolean {
  if (!headline || !reward) return false;
  const headlineWords = new Set(getWords(headline));
  const rewardWords = getWords(reward).filter((word) => !DEAL_WORDS.has(word));
  return rewardWords.length > 0 && rewardWords.every((word) => headlineWords.has(word));
}
