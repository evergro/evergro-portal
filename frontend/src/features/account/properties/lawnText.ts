// The lawn area as a customer reads it: whole square metres, with a thin space before the m².
export const formatArea = (area: number | null): string => (area ? `${Math.round(area).toLocaleString("en-ZA")} m²` : "Not measured yet");

export const getBandText = (band: string | null): string => (band ? band : "We will quote you by hand");

// Three corners make a lawn
export const MINIMUM_CORNERS = 3;
export const hasEnoughCorners = (corners: number): boolean => corners >= MINIMUM_CORNERS;
