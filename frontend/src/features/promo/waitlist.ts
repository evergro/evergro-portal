// Sharing the offer with a neighbour from the waitlist screen: we open a new area when enough neighbours join (spec 027)
export const getNeighbourMessage = (link: string): string => `Evergro Landscapers look after lawns on one monthly price. They open in our area when enough neighbours join, so have a look: ${link}`;

export const getNeighbourWhatsAppUrl = (link: string): string => `https://wa.me/?text=${encodeURIComponent(getNeighbourMessage(link))}`;

// The phone's own share sheet, else WhatsApp with the message, so the button always does something
export async function shareWithNeighbour(link: string, open: (url: string) => void = (url) => window.open(url, "_blank", "noopener")): Promise<void> {
  if (!navigator.share) return open(getNeighbourWhatsAppUrl(link));
  try {
    await navigator.share({ title: "Evergro Landscapers", text: getNeighbourMessage(link).replace(` ${link}`, ""), url: link });
  } catch (error) {
    if (!(error instanceof DOMException && error.name === "AbortError")) open(getNeighbourWhatsAppUrl(link));
  }
}
