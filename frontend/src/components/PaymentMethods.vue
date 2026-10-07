<template>
  <div class="payment-methods">
    <div class="page-header">
      <h1>Payment Methods</h1>
      <p>Manage your saved cards for quick checkout</p>
    </div>

    <div v-if="loading" class="loading">
      <span class="spinner"></span>
      <p>Loading your payment methods...</p>
    </div>

    <div v-else-if="authorizations.length === 0" class="empty-state">
      <div class="empty-icon">💳</div>
      <h3>No payment methods saved</h3>
      <p>Add a card to get started with quick checkout</p>
      <button class="primary-btn" @click="startAddCard" :disabled="adding">
        <span v-if="!adding">Add Payment Method</span>
        <span v-if="adding">Setting up...</span>
      </button>
    </div>

    <div v-else class="cards-grid">
      <div
        v-for="auth in authorizations"
        :key="auth.name"
        class="card-item"
        :class="{ 'is-default': auth.custom_default }"
      >
        <div class="card-header">
          <div class="card-type">
            <img :src="getCardBrandIcon(auth.brand)" :alt="auth.brand" />
            <span>{{ getCardType(auth.card_type) }}</span>
          </div>
          <div v-if="auth.custom_default" class="default-badge">Default</div>
        </div>

        <div class="card-details">
          <div class="card-number">
            **** **** **** {{ auth.last4 }}
          </div>
          <div class="card-expiry">
            Expires {{ auth.exp_month }}/{{ auth.exp_year }}
          </div>
        </div>

        <div class="card-actions">
          <button
            v-if="!auth.custom_default"
            class="secondary-btn"
            @click="setAsDefault(auth.name)
          >
            Set as Default
          </button>
          <button
            class="danger-btn"
            @click="removePaymentMethod(auth.name)
          >
            Remove
          </button>
        </div>
      </div>

      <div class="add-card-card" @click="startAddCard" :class="{ 'adding': adding }">
        <div class="add-card-content">
          <div class="add-card-icon">+</div>
          <h3>Add New Card</h3>
          <p>Add a new payment method for quick checkout</p>
        </div>
      </div>
    </div>

    <!-- Picker Sheet for Paystack -->
    <div v-if="showPickerSheet" class="picker-sheet-overlay" @click="closePickerSheet">
      <div class="picker-sheet" @click.stop>
        <div class="picker-sheet-header">
          <h3>Add Payment Method</h3>
          <button class="close-btn" @click="closePickerSheet">✕</button>
        </div>
        <div class="picker-sheet-content">
          <p>You'll be redirected to Paystack to securely add your payment method</p>
          <div class="paystack-logo">
            <img src="https://cdn.paystack.co/images/logo.svg" alt="Paystack" />
          </div>
        </div>
        <div class="picker-sheet-footer">
          <button class="secondary-btn" @click="closePickerSheet">Cancel</button>
          <button class="primary-btn" @click="proceedToPaystack" :disabled="adding">Continue</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useResource } from 'frappe-ui'

const loading = ref(true)
const adding = ref(false)
const showPickerSheet = ref(false)
const authorizations = ref([])

const getPaymentMethods = useResource({
  endpoint: 'portal.api.get_payment_methods',
  auto: false,
})

const setDefault = useResource({
  endpoint: 'portal.api.set_default_payment_method',
  method: 'POST',
})

const remove = useResource({
  endpoint: 'portal.api.remove_payment_method',
  method: 'POST',
})

const startAddCard = useResource({
  endpoint: 'portal.api.start_add_card',
  method: 'POST',
})

const confirmAddCard = useResource({
  endpoint: 'portal.api.confirm_add_card',
  method: 'POST',
})

onMounted(() => {
  loadPaymentMethods()
})

async function loadPaymentMethods() {
  loading.value = true
  try {
    const response = await getPaymentMethods()
    authorizations.value = response.message || []
  } catch (error) {
    console.error('Failed to load payment methods:', error)
    authorizations.value = []
  } finally {
    loading.value = false
  }
}

async function setAsDefault(name) {
  try {
    await setDefault({ name })
    await loadPaymentMethods()
  } catch (error) {
    console.error('Failed to set as default:', error)
  }
}

async function removePaymentMethod(name) {
  if (!confirm('Are you sure you want to remove this payment method?')) {
    return
  }
  try {
    await remove({ name })
    await loadPaymentMethods()
  } catch (error) {
    console.error('Failed to remove payment method:', error)
  }
}

async function startAddCard() {
  adding.value = true
  showPickerSheet.value = true
}

function closePickerSheet() {
  if (!adding.value) {
    showPickerSheet.value = false
  }
}

async function proceedToPaystack() {
  try {
    const response = await startAddCard()
    // Handle Paystack redirect URL or reference
    if (response.message?.redirect_url) {
      // Open Paystack checkout in a new window
      window.open(response.message.redirect_url, '_blank')
      showPickerSheet.value = false
      adding.value = false
      // Poll for completion
      pollForCardAddition(response.message.reference)
    }
  } catch (error) {
    console.error('Failed to start card addition:', error)
    adding.value = false
    showPickerSheet.value = false
  }
}

async function pollForCardAddition(reference) {
  const maxAttempts = 30
  let attempts = 0

  const pollInterval = setInterval(async () => {
    attempts++

    try {
      const response = await confirmAddCard({ reference })
      if (response.message?.success) {
        clearInterval(pollInterval)
        adding.value = false
        await loadPaymentMethods()
        showSuccess('Card added successfully!')
      }
    } catch (error) {
      console.error('Polling for card addition:', error)
    }

    if (attempts >= maxAttempts) {
      clearInterval(pollInterval)
      adding.value = false
      showError('Card addition timed out. Please try again.')
    }
  }, 2000)
}

function getCardBrandIcon(brand) {
  // Map brand names to icon paths
  const iconMap = {
    'Visa': 'https://cdn.paystack.co/images/visa.png',
    'MasterCard': 'https://cdn.paystack.co/images/mastercard.png',
    'American Express': 'https://cdn.paystack.co/images/american-express.png',
    'Discover': 'https://cdn.paystack.co/images/discover.png',
  }
  return iconMap[brand] || 'https://cdn.paystack.co/images/card.png'
}

function getCardType(cardType) {
  const typeMap = {
    'credit': 'Credit',
    'debit': 'Debit',
    'prepaid': 'Prepaid',
    'commercial': 'Commercial',
  }
  return typeMap[cardType] || cardType
}

function showSuccess(message) {
  // Simple success notification
  alert(message)
}

function showError(message) {
  // Simple error notification
  alert(message)
}
</script>

<style scoped>
.payment-methods {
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

.primary-btn:hover:not(:disabled) {
  background: #15803d;
}

.primary-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.cards-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 20px;
  margin-bottom: 20px;
}

.card-item {
  background: white;
  border: 2px solid #e5e7eb;
  border-radius: 12px;
  padding: 20px;
  position: relative;
  transition: all 0.2s;
}

.card-item.is-default {
  border-color: #16a342;
  background: #f0fdf4;
}

.card-item:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 20px;
}

.card-type {
  display: flex;
  align-items: center;
  gap: 8px;
}

.card-type img {
  height: 32px;
  width: auto;
}

.card-type span {
  font-size: 0.875rem;
  color: #666;
  text-transform: uppercase;
}

.default-badge {
  background: #16a342;
  color: white;
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 0.75rem;
  font-weight: 600;
}

.card-details {
  margin-bottom: 20px;
}

.card-number {
  font-size: 1.125rem;
  font-weight: 600;
  color: #1a1a1a;
  margin-bottom: 8px;
}

.card-expiry {
  font-size: 0.875rem;
  color: #666;
}

.card-actions {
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

.add-card-card {
  background: #f9fafb;
  border: 2px dashed #d1d5db;
  border-radius: 12px;
  padding: 30px;
  cursor: pointer;
  transition: all 0.2s;
  opacity: 0.8;
}

.add-card-card.adding {
  opacity: 0.5;
  cursor: not-allowed;
}

.add-card-card:hover:not(.adding) {
  border-color: #16a342;
  background: #f0fdf4;
  opacity: 1;
}

.add-card-content {
  text-align: center;
}

.add-card-icon {
  font-size: 48px;
  color: #9ca3af;
  margin-bottom: 12px;
}

.add-card-card:hover:not(.adding) .add-card-icon {
  color: #16a342;
}

.add-card-card h3 {
  font-size: 1.125rem;
  font-weight: 600;
  color: #1a1a1a;
  margin-bottom: 8px;
}

.add-card-card p {
  color: #666;
}

.picker-sheet-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.3s;
}

.picker-sheet-overlay:not(.hidden) {
  opacity: 1;
  pointer-events: all;
}

.picker-sheet {
  background: white;
  border-radius: 16px;
  width: 90%;
  max-width: 500px;
  max-height: 90vh;
  overflow: hidden;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}

.picker-sheet-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px;
  border-bottom: 1px solid #e5e7eb;
}

.picker-sheet-header h3 {
  font-size: 1.25rem;
  font-weight: 600;
  color: #1a1a1a;
}

.close-btn {
  background: none;
  border: none;
  font-size: 1.5rem;
  color: #666;
  cursor: pointer;
  padding: 4px;
  border-radius: 4px;
  transition: all 0.2s;
}

.close-btn:hover {
  background: #f3f4f6;
}

.picker-sheet-content {
  padding: 30px 20px;
  text-align: center;
}

.paystack-logo img {
  height: 40px;
  width: auto;
  margin: 20px 0;
}

.picker-sheet-footer {
  display: flex;
  gap: 12px;
  padding: 20px;
  border-top: 1px solid #e5e7eb;
}

@media (max-width: 768px) {
  .cards-grid {
    grid-template-columns: 1fr;
  }

  .picker-sheet {
    width: 95%;
  }
}
</style>