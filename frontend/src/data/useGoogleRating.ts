import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import type { GoogleRating } from "@/types";

// Evergro's Google rating (spec 039). The server answers from its cache, so this never waits on Google
export const useGoogleRating = () =>
  createResource<GoogleRating | null>({ url: `${config.promoApiPath}.get_google_rating`, method: "GET", auto: true });

export const getStars = (rating: number): string => "★".repeat(Math.round(rating)).padEnd(5, "☆");
