<template>
  <div class="service-plans">
    <div class="page-header">
      <h1>Your Service Plans</h1>
      <p>Manage your lawn care service agreements</p>
    </div>

    <div v-if="loading" class="loading">
      <span class="spinner"></span>
      <p>Loading your service plans...</p>
    </div>

    <div v-else-if="plans.length === 0" class="empty-state">
      <div class="empty-icon">📋</div>
      <h3>No service plans found</h3>
      <p>Get started by creating a service plan for your property</p>
      <button class="primary-btn" @click="createPlan">
        Create Service Plan
      </button>
    </div>

    <div v-else class="plans-grid">
      <div
        v-for="plan in plans"
        :key="plan.name"
        class="plan-card"
        :class="{ 'active': plan.status === 'Active' }"
      >
        <div class="plan-header">
          <div class="plan-icon">
            <span v-if="plan.frequency === 'Weekly'">📅</span>
            <span v-if="plan.frequency === 'Bi-Weekly'">📊</span>
            <span v-if="plan.frequency === 'Monthly'">🗓️</span>
          </div>
          <div class="plan-title">
            <h3>{{ plan.service_item || 'Service Plan' }}</h3>
            <span :class="plan.status.toLowerCase()" class="status-badge">
              {{ plan.status }}
            </span>
          </div>
        </div>

        <div class="plan-details">
          <div class="detail-item">
            <span class="detail-label">Frequency:</span>
            <span class="detail-value">{{ plan.frequency }}</span>
          </div>
          <div class="detail-item">
            <span class="detail-label">Price per Visit:</span>
            <span class="detail-value">${{ plan.price_per_visit }}</span>
          </div>
          <div class="detail-item">
            <span class="detail-label">Next Billing:</span>
            <span class="detail-value">{{ plan.next_billing_date }}</span>
          </div>
          <div class="detail-item">
            <span class="detail-label">Next Visit:</span>
            <span class="detail-value">{{ getNextVisitDate(plan) }}</span>
          </div>
        </div>

        <div class="plan-actions">
          <button
            class="secondary-btn"
            @click="viewPlan(plan.name)
          >
            View Details
          </button>
          <button
            v-if="plan.status === 'Active'"
            class="danger-btn"
            @click="pausePlan(plan.name)
          >
            Pause
          </button>
          <button
            v-if="plan.status === 'Paused'"
            class="primary-btn"
            @click="resumePlan(plan.name)
          >
            Resume
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useResource } from 'frappe-ui'

const loading = ref(true)
const plans = ref([])

const getServicePlans = useResource({
  endpoint: 'portal.api.get_service_plans',
  auto: false,
})

const createServicePlan = useResource({
  endpoint: 'portal.api.create_service_plan',
  method: 'POST',
})

const updateServicePlan = useResource({
  endpoint: 'portal.api.update_service_plan',
  method: 'POST',
})

onMounted(() => {
  loadPlans()
})

async function loadPlans() {
  loading.value = true
  try {
    const response = await getServicePlans()
    plans.value = response.message || []
  } catch (error) {
    console.error('Failed to load service plans:', error)
    plans.value = []
  } finally {
    loading.value = false
  }
}

async function createPlan() {
  // In a real implementation, this would open a modal to create a new plan
  console.log('Creating new service plan...')
  // This would be implemented as a modal or form
}

function viewPlan(planName) {
  console.log('Viewing plan:', planName)
  // Navigate to plan details page
}

async function pausePlan(planName) {
  try {
    await updateServicePlan({
      name: planName,
      status: 'Paused'
    })
    await loadPlans()
  } catch (error) {
    console.error('Failed to pause plan:', error)
  }
}

async function resumePlan(planName) {
  try {
    await updateServicePlan({
      name: planName,
      status: 'Active'
    })
    await loadPlans()
  } catch (error) {
    console.error('Failed to resume plan:', error)
  }
}

function getNextVisitDate(plan) {
  if (plan.next_visit_date) {
    return plan.next_visit_date
  }
  // Calculate based on frequency if not available
  const today = new Date()
  if (plan.frequency === 'Weekly') {
    return new Date(today.getTime() + 7 * 24 * 60 * 60 * 1000).toLocaleDateString()
  } else if (plan.frequency === 'Bi-Weekly') {
    return new Date(today.getTime() + 14 * 24 * 60 * 60 * 1000).toLocaleDateString()
  } else {
    return new Date(today.getTime() + 30 * 24 * 60 * 60 * 1000).toLocaleDateString()
  }
}
</script>

<style scoped>
.service-plans {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 30px;
}

.page-header h1 {
  font-size: 2rem;
  font-weight: 600;
  color: #1a1a1a;
  margin-bottom: 8px;
}

.page-header p {
  font-size: 1rem;
  color: #666;
}

.loading {
  text-align: center;
  padding: 60px 20px;
}

.spinner {
  display: inline-block;
  width: 40px;
  height: 40px;
  border: 4px solid #f3f3f3;
  border-top: 4px solid #16a342;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin-bottom: 16px;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.empty-state {
  text-align: center;
  padding: 60px 20px;
  background: #f9fafb;
  border-radius: 12px;
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.empty-state h3 {
  font-size: 1.25rem;
  font-weight: 600;
  color: #1a1a1a;
  margin-bottom: 8px;
}

.empty-state p {
  color: #666;
  margin-bottom: 20px;
}

.plans-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 20px;
}

.plan-card {
  background: white;
  border: 2px solid #e5e7eb;
  border-radius: 12px;
  padding: 20px;
  transition: all 0.2s;
}

.plan-card.active {
  border-color: #16a342;
  background: #f0fdf4;
}

.plan-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.plan-header {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  margin-bottom: 20px;
}

.plan-icon {
  font-size: 2rem;
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f0fdf4;
  border-radius: 8px;
}

.plan-title h3 {
  font-size: 1.25rem;
  font-weight: 600;
  color: #1a1a1a;
  margin-bottom: 8px;
}

.status-badge {
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 0.75rem;
  font-weight: 600;
}

.status-badge.active {
  background: #dcfce7;
  color: #166534;
}

.status-badge.paused {
  background: #fef3c7;
  color: #d97706;
}

.status-badge.cancelled {
  background: #fee2e2;
  color: #dc2626;
}

.plan-details {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 20px;
}

.detail-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.detail-label {
  font-size: 0.875rem;
  color: #666;
  font-weight: 500;
}

.detail-value {
  font-size: 0.875rem;
  color: #1a1a1a;
  font-weight: 600;
}

.plan-actions {
  display: flex;
  gap: 8px;
}

.secondary-btn {
  flex: 1;
  background: white;
  border: 1px solid #d1d5db;
  color: #374151;
  padding: 8px 16px;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.secondary-btn:hover {
  background: #f3f4f6;
}

.danger-btn {
  background: white;
  border: 1px solid #dc2626;
  color: #dc2626;
  padding: 8px 16px;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.danger-btn:hover {
  background: #fef2f2;
}

.primary-btn {
  background: #16a342;
  color: white;
  border: none;
  padding: 8px 16px;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.primary-btn:hover {
  background: #15803d;
}

@media (max-width: 768px) {
  .plans-grid {
    grid-template-columns: 1fr;
  }

  .plan-header {
    flex-direction: column;
    align-items: center;
    text-align: center;
  }

  .detail-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }
}
</style>