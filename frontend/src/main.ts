import { createApp } from "vue";
import { frappeRequest, setConfig } from "frappe-ui";
import App from "./App.vue";
import router from "./router";
import { loadDevelopmentBoot } from "@/config/boot";
import { goToLogin } from "@/config/session";
import "./index.css";

setConfig("resourceFetcher", frappeRequest);
setConfig("fallbackErrorHandler", (error: any) => {
  if ([401, 403].includes(error?.response?.status)) goToLogin();
});

loadDevelopmentBoot().then(() => createApp(App).use(router).mount("#root"));
