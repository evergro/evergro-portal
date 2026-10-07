<template>
  <div class="reviews-page">
    <div class="page-header">
      <h1>Service Reviews</h1>
      <p>See what our customers are saying about your lawn care services</p>
    </div>

    <div class="reviews-summary">
      <div class="summary-card">
        <div class="summary-icon">⭐</div>
        <div class="summary-content">
          <h3>Average Rating</h3>
          <div class="rating-display">
            <span class="rating-number">{{ averageRating }}</span>
            <div class="stars">
              <span v-for="i in 5" :key="i" class="star" :class="{ filled: i <= Math.round(averageRating) }">⭐</span>
            </div>
          </div>
          <p>From {{ reviewCount }} reviews</p>
        </div>
      </div>

      <div class="summary-card">
        <div class="summary-icon">📝</div>
        <div class="summary-content">
          <h3>Total Reviews</h3>
          <div class="review-count">{{ reviewCount }}</div>
          <p>All service reviews</p>
        </div>
      </div>

      <div class="summary-card">
        <div class="summary-icon">👍</div>
        <div class="summary-content">
          <h3>Positive Reviews</h3>
          <div class="positive-count">{{ positiveReviews }}</div>
          <p>{{ positivePercentage }}% positive</p>
        </div>
      </div>
    </div>

    <div class="reviews-filter">
      <button
        :class="{ active: reviewFilter === 'all' }"
        @click="reviewFilter = 'all'"
      >
        All Reviews
      </button>
      <button
        :class="{ active: reviewFilter === 5 }"
        @click="reviewFilter = 5"
      >
        5 Stars
      </button>
      <button
        :class="{ active: reviewFilter === 4 }"
        @click="reviewFilter = 4"
      >
        4 Stars
      </button>
      <button
        :class="{ active: reviewFilter === 3 }"
        @click="reviewFilter = 3"
      >
        3 Stars
      </button>
      <button
        :class="{ active: reviewFilter === 2 }"
        @click="reviewFilter = 2"
      >
        2 Stars
      </button>
      <button
        :class="{ active: reviewFilter === 1 }"
        @click="reviewFilter = 1"
      >
        1 Star
      </button>
    </div>

    <div v-if="loading" class="loading">
      <span class="spinner"></span>
      <p>Loading reviews...</p>
    </div>

    <div v-else-if="filteredReviews.length === 0" class="no-reviews">
      <div class="empty-icon">📝</div>
      <h3>No Reviews Found</h3>
      <p v-if="reviewFilter !== 'all' && reviewFilter !== null">Try adjusting your filter to see more reviews.</p>
      <p v-else>You haven't received any reviews yet. Once you complete service visits, customers will be able to leave reviews.</p>
    </div>

    <div v-else class="reviews-list">
      <div
        v-for="review in filteredReviews"
        :key="review.id"
        class="review-card"
      >
        <div class="review-header">
          <div class="reviewer-info">
            <div class="reviewer-avatar">
              {{ review.customerName.charAt(0) }}
            </div>
            <div class="reviewer-details">
              <h4>{{ review.customerName }}</h4>
              <div class="review-date">{{ review.date }}</div>
            </div>
          </div>
          <div class="review-rating">
            <div class="stars">
              <span v-for="i in 5" :key="i" class="star" :class="{ filled: i <= review.rating }">⭐</span>
            </div>
            <div class="rating-text">{{ review.rating }} out of 5</div>
          </div>
        </div>

        <div class="review-content">
          <p>{{ review.comment }}</p>
        </div>

        <div class="review-photos" v-if="review.photos && review.photos.length > 0">
          <div
            v-for="(photo, index) in review.photos"
            :key="index"
            class="review-photo"
          >
            <img :src="photo" :alt=\"Review photo ${index + 1}\" />
          </div>
        </div>

        <div class="review-service">
          <span class="service-label">Service:</span>
          <span class="service-name">{{ review.serviceName }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useResource } from 'frappe-ui'

const loading = ref(true)
const reviewFilter = ref('all')
const reviews = ref([])

const getReviews = useResource({
  endpoint: 'portal.api.get_reviews',
  auto: false,
})

onMounted(() => {
  loadReviews()
})

async function loadReviews() {
  loading.value = true
  try {
    const response = await getReviews()
    reviews.value = response.message || []
  } catch (error) {
    console.error('Failed to load reviews:', error)
    reviews.value = []
  } finally {
    loading.value = false
  }
}

const filteredReviews = computed(() => {
  if (reviewFilter.value === 'all' || reviewFilter.value === null) {
    return reviews.value
  }
  return reviews.value.filter(review => review.rating === reviewFilter.value)
})

const averageRating = computed(() => {
  if (reviews.value.length === 0) return 0
  const sum = reviews.value.reduce((acc, review) => acc + review.rating, 0)
  return (sum / reviews.value.length).toFixed(1)
})

const reviewCount = computed(() => reviews.value.length)

const positiveReviews = computed(() => {
  return reviews.value.filter(review => review.rating >= 4).length
})

const positivePercentage = computed(() => {
  if (reviews.value.length === 0) return 0
  return Math.round((positiveReviews.value / reviewCount.value) * 100)
})
</script>

<style scoped>
.reviews-page {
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

.reviews-summary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 20px;
  margin-bottom: 40px;
}

.summary-card {
  background: white;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  display: flex;
  align-items: center;
  gap: 20px;
}

.summary-icon {
  font-size: 2.5rem;
  width: 60px;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f0fdf4;
  border-radius: 12px;
}

.summary-content {
  flex: 1;
}

.summary-content h3 {
  font-size: 1.125rem;
  font-weight: 600;
  color: #1a1a1a;
  margin-bottom: 8px;
}

.rating-display {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.rating-number {
  font-size: 2rem;
  font-weight: 700;
  color: #1a1a1a;
}

.stars {
  display: flex;
  gap: 2px;
}

.star {
  color: #e5e7eb;
  font-size: 1.25rem;
}

.star.filled {
  color: #fbbf24;
}

.review-count, .positive-count {
  font-size: 2rem;
  font-weight: 700;
  color: #16a342;
}

.reviews-filter {
  display: flex;
  gap: 8px;
  margin-bottom: 30px;
  flex-wrap: wrap;
}

.reviews-filter button {
  padding: 8px 16px;
  background: white;
  border: 1px solid #d1d5db;
  color: #374151;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.reviews-filter button.active {
  background: #16a342;
  color: white;
  border-color: #16a342;
}

.reviews-filter button:hover:not(.active) {
  background: #f3f4f6;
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

.no-reviews {
  text-align: center;
  padding: 60px 20px;
  background: #f9fafb;
  border-radius: 12px;
}

.no-reviews .empty-icon {
  font-size: 3rem;
  margin-bottom: 16px;
}

.no-reviews h3 {
  font-size: 1.5rem;
  font-weight: 600;
  color: #1a1a1a;
  margin-bottom: 8px;
}

.no-reviews p {
  color: #666;
  max-width: 400px;
  margin: 0 auto;
}

.reviews-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.review-card {
  background: white;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.review-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 20px;
}

.reviewer-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.reviewer-avatar {
  width: 40px;
  height: 40px;
  background: #16a342;
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
}

.reviewer-details h4 {
  font-size: 1.125rem;
  font-weight: 600;
  color: #1a1a1a;
  margin-bottom: 4px;
}

.reviewer-details .review-date {
  font-size: 0.875rem;
  color: #666;
}

.review-rating {
  text-align: right;
}

.review-rating .stars {
  justify-content: flex-end;
  margin-bottom: 4px;
}

.review-rating .rating-text {
  font-size: 0.875rem;
  color: #666;
}

.review-content p {
  color: #374151;
  line-height: 1.6;
  margin-bottom: 20px;
}

.review-photos {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.review-photo img {
  width: 80px;
  height: 80px;
  object-fit: cover;
  border-radius: 8px;
}

.review-service {
  padding-top: 20px;
  border-top: 1px solid #e5e7eb;
  font-size: 0.875rem;
  color: #666;
}

.review-service .service-label {
  font-weight: 600;
}

@media (max-width: 768px) {
  .reviews-summary {
    grid-template-columns: 1fr;
  }

  .review-header {
    flex-direction: column;
    gap: 16px;
  }

  .review-rating {
    text-align: left;
  }

  .review-photos {
    flex-wrap: wrap;
  }

  .review-photo img {
    width: 60px;
    height: 60px;
  }
}
</style>