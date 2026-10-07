<template>
  <div class="account-page">
    <div class="page-header">
      <h1>Your Account</h1>
      <p>Manage your profile, addresses, and settings</p>
    </div>

    <div class="account-tabs">
      <div class="tab-header">
        <button
          :class="{ active: activeTab === 'profile' }"
          @click="activeTab = 'profile'"
        >
          Profile
        </button>
        <button
          :class="{ active: activeTab === 'payment-methods' }"
          @click="activeTab = 'payment-methods'"
        >
          Payment Methods
        </button>
        <button
          :class="{ active: activeTab === 'notifications' }"
          @click="activeTab = 'notifications'"
        >
          Notifications
        </button>
      </div>

      <div class="tab-content">
        <div v-if="activeTab === 'profile'" class="profile-section">
          <div class="section-header">
            <h3>Personal Information</h3>
            <p>Update your profile details</p>
          </div>
          <form @submit.prevent="updateProfile" class="profile-form">
            <div class="form-group">
              <label for="firstName">First Name</label>
              <input
                id="firstName"
                v-model="profile.firstName"
                type="text"
                placeholder="Enter your first name"
              />
            </div>
            <div class="form-group">
              <label for="lastName">Last Name</label>
              <input
                id="lastName"
                v-model="profile.lastName"
                type="text"
                placeholder="Enter your last name"
              />
            </div>
            <div class="form-group">
              <label for="email">Email</label>
              <input
                id="email"
                v-model="profile.email"
                type="email"
                placeholder="Enter your email"
              />
            </div>
            <button type="submit" class="primary-btn">Save Changes</button>
          </form>
        </div>

        <div v-else-if="activeTab === 'payment-methods'" class="payment-methods-section">
          <PaymentMethods />
        </div>

        <div v-else-if="activeTab === 'notifications'" class="notifications-section">
          <NotificationPreferences />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useResource } from 'frappe-ui'
import PaymentMethods from './PaymentMethods.vue'
import NotificationPreferences from './NotificationPreferences.vue'

const activeTab = ref('profile')
const loading = ref(false)

const profile = ref({
  firstName: '',
  lastName: '',
  email: '',
})

const updateProfile = useResource({
  endpoint: 'portal.api.update_profile',
  method: 'POST',
})

onMounted(() => {
  loadProfile()
})

async function loadProfile() {
  loading.value = true
  try {
    const response = await getProfile()
    profile.value = response.message || {}
  } catch (error) {
    console.error('Failed to load profile:', error)
  } finally {
    loading.value = false
  }
}

async function updateProfile() {
  try {
    await updateProfile({ ...profile.value })
    alert('Profile updated successfully!')
  } catch (error) {
    console.error('Failed to update profile:', error)
  }
}

const getProfile = useResource({
  endpoint: 'portal.api.get_profile',
  auto: false,
})
</script>

<style scoped>
.account-page {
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

.account-tabs {
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  overflow: hidden;
}

.tab-header {
  display: flex;
  border-bottom: 2px solid #e5e7eb;
}

.tab-header button {
  flex: 1;
  padding: 16px;
  background: none;
  border: none;
  font-size: 1rem;
  font-weight: 500;
  color: #666;
  cursor: pointer;
  transition: all 0.2s;
  border-bottom: 2px solid transparent;
}

.tab-header button.active {
  color: #16a342;
  border-bottom-color: #16a342;
  background: #f0fdf4;
}

.tab-header button:hover:not(.active) {
  background: #f9fafb;
}

.tab-content {
  padding: 30px;
}

.section-header {
  margin-bottom: 24px;
}

.section-header h3 {
  font-size: 1.5rem;
  font-weight: 600;
  color: #1a1a1a;
  margin-bottom: 8px;
}

.section-header p {
  color: #666;
}

.profile-form {
  max-width: 600px;
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  margin-bottom: 8px;
  font-size: 0.875rem;
  font-weight: 500;
  color: #374151;
}

.form-group input {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  font-size: 1rem;
  transition: all 0.2s;
}

.form-group input:focus {
  outline: none;
  border-color: #16a342;
  box-shadow: 0 0 0 3px rgba(22, 163, 65, 0.1);
}

.primary-btn {
  background: #16a342;
  color: white;
  border: none;
  padding: 12px 24px;
  border-radius: 8px;
  font-size: 1rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.primary-btn:hover {
  background: #15803d;
}

@media (max-width: 768px) {
  .tab-header {
    flex-direction: column;
  }

  .tab-content {
    padding: 20px;
  }
}
</style>