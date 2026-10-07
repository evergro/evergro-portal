<template>
  <div class="notification-preferences">
    <div class="page-header">
      <h1>Notification Settings</h1>
      <p>Choose how you want to be notified about your lawn care</p>
    </div>

    <div class="settings-container">
      <div class="setting-card">
        <div class="setting-header">
          <div class="setting-icon">🌱</div>
          <div class="setting-title">
            <h3>Visit Reminders</h3>
            <p>Get notified before your scheduled service visits</p>
          </div>
        </div>
        <div class="setting-controls">
          <div class="toggle-group">
            <div class="toggle-item">
              <label class="toggle-switch">
                <input type="checkbox" v-model="preferences.visit_reminders_email" />
                <span class="toggle-slider"></span>
              </label>
              <span class="toggle-label">Email</span>
            </div>
            <div class="toggle-item">
              <label class="toggle-switch">
                <input type="checkbox" v-model="preferences.visit_reminders_whatsapp" />
                <span class="toggle-slider"></span>
              </label>
              <span class="toggle-label">WhatsApp</span>
            </div>
          </div>
        </div>
      </div>

      <div class="setting-card">
        <div class="setting-header">
          <div class="setting-icon">🚚</div>
          <div class="setting-title">
            <h3>Crew on the Way</h3>
            <p>Alert when your crew is arriving for your visit</p>
          </div>
        </div>
        <div class="setting-controls">
          <div class="toggle-group">
            <div class="toggle-item">
              <label class="toggle-switch">
                <input type="checkbox" v-model="preferences.crew_on_the_way_email" />
                <span class="toggle-slider"></span>
              </label>
              <span class="toggle-label">Email</span>
            </div>
            <div class="toggle-item">
              <label class="toggle-switch">
                <input type="checkbox" v-model="preferences.crew_on_the_way_whatsapp" />
                <span class="toggle-slider"></span>
              </label>
              <span class="toggle-label">WhatsApp</span>
            </div>
          </div>
        </div>
      </div>

      <div class="setting-card">
        <div class="setting-header">
          <div class="setting-icon">✅</div>
          <div class="setting-title">
            <h3>Visit Completed</h3>
            <p>Confirm when your service visit is finished</p>
          </div>
        </div>
        <div class="setting-controls">
          <div class="toggle-group">
            <div class="toggle-item">
              <label class="toggle-switch">
                <input type="checkbox" v-model="preferences.visit_completed_email" />
                <span class="toggle-slider"></span>
              </label>
              <span class="toggle-label">Email</span>
            </div>
            <div class="toggle-item">
              <label class="toggle-switch">
                <input type="checkbox" v-model="preferences.visit_completed_whatsapp" />
                <span class="toggle-slider"></span>
              </label>
              <span class="toggle-label">WhatsApp</span>
            </div>
          </div>
        </div>
      </div>

      <div class="setting-card">
        <div class="setting-header">
          <div class="setting-icon">💳</div>
          <div class="setting-title">
            <h3>Payment Notifications</h3>
            <p>Receive alerts about payments and invoices</p>
          </div>
        </div>
        <div class="setting-controls">
          <div class="toggle-group">
            <div class="toggle-item">
              <label class="toggle-switch">
                <input type="checkbox" v-model="preferences.invoice_payment_email" />
                <span class="toggle-slider"></span>
              </label>
              <span class="toggle-label">Email</span>
            </div>
            <div class="toggle-item">
              <label class="toggle-switch">
                <input type="checkbox" v-model="preferences.invoice_payment_whatsapp" />
                <span class="toggle-slider"></span>
              </label>
              <span class="toggle-label">WhatsApp</span>
            </div>
          </div>
        </div>
      </div>

      <div class="setting-card">
        <div class="setting-header">
          <div class="setting-icon">🎁</div>
          <div class="setting-title">
            <h3>Promos & Offers</h3>
            <p>Get updates about special deals and promotions</p>
          </div>
        </div>
        <div class="setting-controls">
          <div class="toggle-group">
            <div class="toggle-item">
              <label class="toggle-switch">
                <input type="checkbox" v-model="preferences.promos_offers_email" />
                <span class="toggle-slider"></span>
              </label>
              <span class="toggle-label">Email</span>
            </div>
            <div class="toggle-item">
              <label class="toggle-switch">
                <input type="checkbox" v-model="preferences.promos_offers_whatsapp" />
                <span class="toggle-slider"></span>
              </label>
              <span class="toggle-label">WhatsApp</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="action-buttons">
      <button class="primary-btn" @click="savePreferences" :disabled="saving">
        <span v-if="!saving">Save Preferences</span>
        <span v-if="saving">Saving...</span>
      </button>
    </div>

    <div v-if="successMessage" class="success-message">
      <span>✅</span>
      <p>{{ successMessage }}</p>
    </div>

    <div v-if="errorMessage" class="error-message">
      <span>❌</span>
      <p>{{ errorMessage }}</p>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useResource } from 'frappe-ui'

const loading = ref(true)
const saving = ref(false)
const successMessage = ref('')
const errorMessage = ref('')

const preferences = reactive({
  customer: '',
  visit_reminders_email: false,
  visit_reminders_whatsapp: false,
  crew_on_the_way_email: false,
  crew_on_the_way_whatsapp: false,
  visit_completed_email: false,
  visit_completed_whatsapp: false,
  invoice_payment_email: false,
  invoice_payment_whatsapp: false,
  promos_offers_email: false,
  promos_offers_whatsapp: false,
})

const getNotificationPreferences = useResource({
  endpoint: 'portal.api.get_notification_preferences',
  auto: false,
})

const saveNotificationPreferences = useResource({
  endpoint: 'portal.api.save_notification_preferences',
  method: 'POST',
})

onMounted(() => {
  loadPreferences()
})

async function loadPreferences() {
  loading.value = true
  try {
    const response = await getNotificationPreferences()
    if (response.message) {
      Object.assign(preferences, response.message)
    }
  } catch (error) {
    console.error('Failed to load notification preferences:', error)
    errorMessage.value = 'Failed to load preferences. Please try again.'
    setTimeout(() => {
      errorMessage.value = ''
    }, 5000)
  } finally {
    loading.value = false
  }
}

async function savePreferences() {
  saving.value = true
  errorMessage.value = ''
  successMessage.value = ''

  try {
    await saveNotificationPreferences(preferences)
    successMessage.value = 'Preferences saved successfully!'
    setTimeout(() => {
      successMessage.value = ''
    }, 3000)
  } catch (error) {
    console.error('Failed to save preferences:', error)
    errorMessage.value = 'Failed to save preferences. Please try again.'
    setTimeout(() => {
      errorMessage.value = ''
    }, 5000)
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.notification-preferences {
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

.settings-container {
  display: flex;
  flex-direction: column;
  gap: 20px;
  margin-bottom: 30px;
}

.setting-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  transition: all 0.2s;
}

.setting-card:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
}

.setting-header {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  margin-bottom: 20px;
}

.setting-icon {
  font-size: 2rem;
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f0fdf4;
  border-radius: 8px;
}

.setting-title h3 {
  font-size: 1.25rem;
  font-weight: 600;
  color: #1a1a1a;
  margin-bottom: 4px;
}

.setting-title p {
  font-size: 0.875rem;
  color: #666;
}

.toggle-group {
  display: flex;
  gap: 32px;
  justify-content: center;
}

.toggle-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.toggle-switch {
  position: relative;
  display: inline-block;
  width: 48px;
  height: 24px;
}

.toggle-switch input {
  opacity: 0;
  width: 0;
  height: 0;
}

.toggle-slider {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: #d1d5db;
  border-radius: 24px;
  transition: 0.3s;
  cursor: pointer;
}

.toggle-slider:before {
  position: absolute;
  content: "";
  left: 4px;
  bottom: 4px;
  width: 16px;
  height: 16px;
  background-color: white;
  border-radius: 50%;
  transition: 0.3s;
}

.toggle-switch input:checked + .toggle-slider {
  background-color: #16a342;
}

.toggle-switch input:checked + .toggle-slider:before {
  transform: translateX(24px);
}

.toggle-label {
  font-size: 0.875rem;
  color: #374151;
  font-weight: 500;
}

.action-buttons {
  display: flex;
  justify-content: center;
  margin-top: 30px;
}

.primary-btn {
  background: #16a342;
  color: white;
  border: none;
  padding: 12px 32px;
  border-radius: 8px;
  font-size: 1rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.primary-btn:hover:not(:disabled) {
  background: #15803d;
}

.primary-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.success-message, .error-message {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  border-radius: 8px;
  margin-top: 20px;
  font-size: 0.875rem;
}

.success-message {
  background: #f0fdf4;
  color: #166534;
}

.error-message {
  background: #fef2f2;
  color: #dc2626;
}

@media (max-width: 768px) {
  .toggle-group {
    flex-direction: column;
    gap: 16px;
    align-items: flex-start;
  }

  .setting-header {
    flex-direction: column;
    align-items: center;
    text-align: center;
  }
}
</style>