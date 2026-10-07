// Router configuration for the portal app
import { createRouter, createWebHistory } from 'vue-router'

import PaymentMethods from './components/PaymentMethods.vue'
import NotificationPreferences from './components/NotificationPreferences.vue'
import ServicePlanList from './components/ServicePlanList.vue'
import ServiceVisitList from './components/ServiceVisitList.vue'
import Account from './components/Account.vue'
import Support from './components/Support.vue'
import Reviews from './components/Reviews.vue'

const routes = [
  { path: '/', redirect: '/payment-methods' },
  { path: '/payment-methods', component: PaymentMethods },
  { path: '/notification-preferences', component: NotificationPreferences },
  { path: '/service-plans', component: ServicePlanList },
  { path: '/service-visits', component: ServiceVisitList },
  { path: '/account', component: Account },
  { path: '/support', component: Support },
  { path: '/reviews', component: Reviews },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router