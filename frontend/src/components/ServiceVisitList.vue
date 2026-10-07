<template>
  <div class="service-visits">
    <div class="page-header">
      <h1>Your Service Visits</h1>
      <p>Track your upcoming and completed lawn care visits</p>
    </div>

    <div class="tabs">
      <button
        :class="{ 'active': activeTab === 'upcoming' }"
        @click="activeTab = 'upcoming'"
      >
        Upcoming
      </button>
      <button
        :class="{ 'active': activeTab === 'completed' }"
        @click="activeTab = 'completed'"
      >
        Completed
      </button>
    </div>

    <div v-if="loading" class="loading">
      <span class="spinner"></span>
      <p>Loading service visits...</p>
    </div>

    <div v-else-if="filteredVisits.length === 0" class="empty-state">
      <div class="empty-icon">📝</div>
      <h3>No {{ activeTab }} visits found</h3>
      <p v-if="activeTab === 'upcoming'">
        You don't have any upcoming service visits scheduled.
      </p>
      <p v-else>
        You haven't completed any service visits yet.
      </p>
    </div>

    <div v-else class="visits-list">
      <div
        v-for="visit in filteredVisits"
        :key="visit.name"
        class="visit-card"
        :class="visit.status.toLowerCase().replace(' ', '-')"
      >
        <div class="visit-header">
          <div class="visit-date">
            <div class="date-day">{{ getDayOfWeek(visit.scheduled_date) }}</div>
            <div class="date-number">{{ getDayOfMonth(visit.scheduled_date) }}</div>
          </div>
          <div class="visit-info">
            <h3>{{ getPlanName(visit.service_plan) }}</h3>
            <p>{{ visit.service_address || 'Service location' }}</p>
          </div>
          <div class="visit-status">
            <span :class="visit.status.toLowerCase().replace(' ', '-')" class="status-badge">
              {{ visit.status }}
            </span>
          </div>
        </div>

        <div class="visit-details">
          <div class="detail-item">
            <span class="detail-icon">⏰</span>
            <span>Schedule: {{ visit.scheduled_date }}</span>
          </div>
          <div class="detail-item" v-if="visit.crew_lead">
            <span class="detail-icon">👥</span>
            <span>Crew Lead: {{ visit.crew_lead }}</span>
          </div>
          <div class="detail-item" v-if="visit.reason_code && visit.status.includes('Skipped')">
            <span class="detail-icon">⚠️</span>
            <span>Reason: {{ visit.reason_code }}</span>
          </div>
        </div>

        <div class="visit-actions">
          <button
            class="secondary-btn"
            @click="viewVisit(visit.name)
          >
            View Details
          </button>
          <button
            v-if="visit.status === 'Scheduled'"
            class="primary-btn"
            @click="startVisit(visit.name)
          >
            Start Visit
          </button>
          <button
            v-if="visit.status.includes('Skipped')"
            class="secondary-btn"
            @click="rescheduleVisit(visit.name)
          >
            Reschedule
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useResource } from 'frappe-ui'

const loading = ref(true)
const activeTab = ref('upcoming')
const visits = ref([])

const getServiceVisits = useResource({
  endpoint: 'portal.api.get_service_visits',
  auto: false,
})

const updateServiceVisit = useResource({
  endpoint: 'portal.api.update_service_visit',
  method: 'POST',
})

onMounted(() => {
  loadVisits()
})

async function loadVisits() {
  loading.value = true
  try {
    const response = await getServiceVisits()
    visits.value = response.message || []
  } catch (error) {
    console.error('Failed to load service visits:', error)
    visits.value = []
  } finally {
    loading.value = false
  }
}

const filteredVisits = computed(() => {
  return visits.value.filter(visit => {
    if (activeTab.value === 'upcoming') {
      return ['Scheduled'].includes(visit.status)
    } else {
      return ['Completed', 'Skipped – Customer', 'Skipped – Evergro'].includes(visit.status)
    }
  })
})

function getDayOfWeek(dateString) {
  const date = new Date(dateString)
  return date.toLocaleDateString('en-US', { weekday: 'short' }).toUpperCase()
}

function getDayOfMonth(dateString) {
  const date = new Date(dateString)
  return date.getDate()
}

function getPlanName(planName) {
  // In a real implementation, we would fetch the plan name
  return planName || 'Service Plan'
}

function viewVisit(visitName) {
  console.log('Viewing visit:', visitName)
  // Navigate to visit details page
}

async function startVisit(visitName) {
  try {
    await updateServiceVisit({
      name: visitName,
      status: 'Completed'
    })
    await loadVisits()
  } catch (error) {
    console.error('Failed to start visit:', error)
  }
}

function rescheduleVisit(visitName) {
  console.log('Rescheduling visit:', visitName)
  // Open reschedule modal
}
</script>

<style scoped>
.service-visits {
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

.tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 30px;
  border-bottom: 2px solid #e5e7eb;
}

.tabs button {
  padding: 12px 24px;
  background: none;
  border: none;
  border-bottom: 2px solid transparent;
  font-size: 1rem;
  font-weight: 500;
  color: #666;
  cursor: pointer;
  transition: all 0.2s;
}

.tabs button.active {
  color: #16a342;
  border-bottom-color: #16a342;
}

.tabs button:hover {
  color: #16a342;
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
  max-width: 400px;
  margin: 0 auto;
}

.visits-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.visit-card {
  background: white;
  border: 2px solid #e5e7eb;
  border-radius: 12px;
  padding: 20px;
  transition: all 0.2s;
}

.visit-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.visit-card.scheduled {
  border-left: 4px solid #16a342;
}

.visit-card.completed {
  border-left: 4px solid #3b82f6;
}

.visit-card.skipped-customer {
  border-left: 4px solid #f59e0b;
}

.visit-card.skipped-evergro {
  border-left: 4px solid #dc2626;
}

.visit-header {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 20px;
}

.visit-date {
  text-align: center;
  padding: 12px;
  background: #f0fdf4;
  border-radius: 8px;
  min-width: 60px;
}

.date-day {
  font-size: 0.75rem;
  font-weight: 600;
  color: #16a342;
  margin-bottom: 4px;
}

.date-number {
  font-size: 1.5rem;
  font-weight: 700;
  color: #1a1a1a;
}

.visit-info {
  flex: 1;
}

.visit-info h3 {
  font-size: 1.125rem;
  font-weight: 600;
  color: #1a1a1a;
  margin-bottom: 4px;
}

.visit-info p {
  font-size: 0.875rem;
  color: #666;
}

.visit-status {
  text-align: right;
}

.status-badge {
  padding: 4px 12px;
  border-radius: 4px;
  font-size: 0.75rem;
  font-weight: 600;
  display: inline-block;
  margin-top: 4px;
}

.status-badge.scheduled {
  background: #dcfce7;
  color: #166534;
}

.status-badge.completed {
  background: #dbeafe;
  color: #1e40af;
}

.status-badge.skipped-customer {
  background: #fef3c7;
  color: #d97706;
}

.status-badge.skipped-evergro {
  background: #fee2e2;
  color: #dc2626;
}

.visit-details {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 20px;
}

.detail-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.875rem;
  color: #374151;
}

.detail-icon {
  font-size: 1rem;
}

.visit-actions {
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

.primary-btn {
  flex: 1;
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
  .visit-header {
    flex-direction: column;
    align-items: flex-start;
  }

  .visit-date {
    align-self: flex-start;
  }

  .visit-status {
    align-self: flex-start;
    text-align: left;
  }

  .visit-actions {
    flex-direction: column;
  }
}
</style>