import { createApp } from "vue";
import { frappeRequest, setConfig } from "frappe-ui";
import App from "./App.vue";
import router from "./router";
import { loadDevelopmentBoot } from "@/config/boot";
import { handleRequestError } from "@/config/session";
import { listenForInstallPrompt, registerServiceWorker } from "@/features/install/install";
import "./index.css";

setConfig("resourceFetcher", frappeRequest);
setConfig("fallbackErrorHandler", handleRequestError);
// Installable on a phone (spec 036): the worker caches the app shell, and Android's install prompt is kept for Home
registerServiceWorker();
listenForInstallPrompt();

// Mount after the first route resolves, so a promo page never renders the portal header (and its profile call) for a moment.
const app = createApp(App).use(router);
loadDevelopmentBoot()
  .then(() => router.isReady())
  .then(() => app.mount("#root"));
