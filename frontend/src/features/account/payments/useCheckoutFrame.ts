import { onBeforeUnmount, onMounted, ref, type Ref } from "vue";

// What the frappe_paystack checkout page posts to the page that frames it
type CheckoutMessage =
  | { source: "paystack-checkout"; type: "height"; height: number }
  | { source: "paystack-checkout"; type: "overlay"; open: boolean }
  | { source: "paystack-checkout"; type: "result"; status: "paid"; reference: string };

// Listens to the framed checkout: grows the frame to its page, fills the screen while Paystack's popup is open,
// and says when the payment went through. Messages from any other window or origin are ignored.
export function useCheckoutFrame(frame: Ref<HTMLIFrameElement | undefined>) {
  const height = ref(720);
  const isOverlayOpen = ref(false);
  const isPaid = ref(false);

  function onMessage(event: MessageEvent<CheckoutMessage>) {
    const message = event.data;
    if (event.origin !== window.location.origin || event.source !== frame.value?.contentWindow) return;
    if (message?.source !== "paystack-checkout") return;
    if (message.type === "height") height.value = message.height;
    if (message.type === "overlay") isOverlayOpen.value = message.open;
    if (message.type === "result" && message.status === "paid") isPaid.value = true;
  }

  onMounted(() => window.addEventListener("message", onMessage));
  onBeforeUnmount(() => window.removeEventListener("message", onMessage));
  return { height, isOverlayOpen, isPaid, onMessage };
}
