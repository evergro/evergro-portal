// The width (Tailwind `lg`) from which Schedule shows the visit beside the list instead of full screen
export const WIDE_SCREEN_QUERY = "(min-width: 1024px)";

export const isWideScreen = () => window.matchMedia(WIDE_SCREEN_QUERY).matches;
