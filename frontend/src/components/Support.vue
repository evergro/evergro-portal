<template>
  <div class="support-page">
    <div class="page-header">
      <h1>Support & Help</h1>
      <p>Get assistance with your lawn care services</p>
    </div>

    <div class="support-container">
      <div class="support-card">
        <div class="support-icon">💬</div>
        <div class="support-content">
          <h3>Chat with Support</h3>
          <p>Need help right now? Chat with our support team for immediate assistance.</p>
          <button class="primary-btn" @click="startChat">Start Chat</button>
        </div>
      </div>

      <div class="support-card">
        <div class="support-icon">📋</div>
        <div class="support-content">
          <h3>Help Center</h3>
          <p>Browse our FAQ and help articles for common questions.</p>
          <button class="secondary-btn" @click="viewHelpCenter">View Help Center</button>
        </div>
      </div>

      <div class="support-card">
        <div class="support-icon">📞</div>
        <div class="support-content">
          <h3>Contact Support</h3>
          <p>Can't find what you're looking for? Contact us directly.</p>
          <button class="secondary-btn" @click="contactSupport">Contact Support</button>
        </div>
      </div>
    </div>

    <div class="recent-issues" v-if="recentIssues.length > 0">
      <h3>Recent Issues</h3>
      <div class="issues-list">
        <div
          v-for="issue in recentIssues"
          :key="issue.id"
          class="issue-card"
          :class="issue.status.toLowerCase()"
        >
          <div class="issue-header">
            <h4>{{ issue.title }}</h4>
            <span :class="issue.status.toLowerCase()" class="status-badge">{{
              issue.status
            }}</span>
          </div>
          <div class="issue-content">
            <p>{{ issue.description }}</p>
            <div class="issue-meta">
              <span>Created: {{ issue.createdDate }}</span>
              <span v-if="issue.lastUpdate">Last updated: {{ issue.lastUpdate }}</span>
            </div>
          </div>
          <div class="issue-actions">
            <button class="secondary-btn" @click="viewIssue(issue.id)">View Details</button>
            <button class="danger-btn" @click="closeIssue(issue.id)">Close Issue</button>
          </div>
        </div>
      </div>
    </div>

    <div class="no-issues" v-else>
      <div class="empty-icon">💼</div>
      <h3>No Support Issues</h3>
      <p>You don't have any open support issues. Need help? Start a chat with our support team.</p>
      <button class="primary-btn" @click="startChat">Start Support Chat</button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useResource } from 'frappe-ui'

const loading = ref(true)
const recentIssues = ref([])

const getIssues = useResource({
  endpoint: 'portal.api.get_issues',
  auto: false,
})

const createIssue = useResource({
  endpoint: 'portal.api.create_issue',
  method: 'POST',
})

const updateIssue = useResource({
  endpoint: 'portal.api.update_issue',
  method: 'POST',
})

const closeIssue = useResource({
  endpoint: 'portal.api.close_issue',
  method: 'POST',
})

onMounted(() => {
  loadIssues()
})

async function loadIssues() {
  loading.value = true
  try {
    const response = await getIssues()
    recentIssues.value = response.message || []
  } catch (error) {
    console.error('Failed to load issues:', error)
    recentIssues.value = []
  } finally {
    loading.value = false
  }
}

async function startChat() {
  // Open chat widget or modal
  console.log('Starting chat with support')
  // For now, just create a new issue
  const issue = {
    title: 'General Support Question',
    description: 'I need help with...',
    status: 'Open',
  }

  try {
    const response = await createIssue(issue)
    await loadIssues()
  } catch (error) {
    console.error('Failed to create issue:', error)
  }
}

async function viewIssue(id) {
  console.log('Viewing issue:', id)
  // Navigate to issue details page
}

async function closeIssue(issueId) {
  if (confirm('Are you sure you want to close this issue?')) {
    try {
      await closeIssue({ id: issueId })
      await loadIssues()
    } catch (error) {
      console.error('Failed to close issue:', error)
    }
  }
}

function viewHelpCenter() {
  console.log('Viewing help center')
  // Navigate to help center page or modal
}

function contactSupport() {
  console.log('Contacting support')
  // Open contact form or modal
}
</script>

<style scoped>
.support-page {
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

.support-container {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 20px;
  margin-bottom: 40px;
}

.support-card {
  background: white;
  border-radius: 12px;
  padding: 30px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  transition: all 0.2s;
  display: flex;
  align-items: flex-start;
  gap: 20px;
}

.support-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
}

.support-icon {
  font-size: 2.5rem;
  width: 60px;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f0fdf4;
  border-radius: 12px;
}

.support-content {
  flex: 1;
}

.support-content h3 {
  font-size: 1.25rem;
  font-weight: 600;
  color: #1a1a1a;
  margin-bottom: 8px;
}

.support-content p {
  color: #666;
  margin-bottom: 20px;
  line-height: 1.5;
}

.support-actions {
  display: flex;
  gap: 12px;
}

.recent-issues {
  margin-top: 40px;
}

.recent-issues h3 {
  font-size: 1.5rem;
  font-weight: 600;
  color: #1a1a1a;
  margin-bottom: 20px;
}

.issues-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.issue-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  border-left: 4px solid #d1d5db;
}

.issue-card.open {
  border-left-color: #16a342;
}

.issue-card.in-progress {
  border-left-color: #3b82f6;
}

.issue-card.resolved {
  border-left-color: #84cc16;
}

.issue-card.closed {
  border-left-color: #ef4444;
}

.issue-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.issue-header h4 {
  font-size: 1.125rem;
  font-weight: 600;
  color: #1a1a1a;
  margin: 0;
}

.status-badge {
  padding: 4px 12px;
  border-radius: 4px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
}

.status-badge.open {
  background: #dcfce7;
  color: #166534;
}

.status-badge.in-progress {
  background: #dbeafe;
  color: #1e40af;
}

.status-badge.resolved {
  background: #f0fdf4;
  color: #15803d;
}

.status-badge.closed {
  background: #fef2f2;
  color: #dc2626;
}

.issue-content p {
  color: #374151;
  margin-bottom: 12px;
  line-height: 1.5;
}

.issue-meta {
  display: flex;
  gap: 20px;
  font-size: 0.875rem;
  color: #666;
  margin-bottom: 16px;
}

.issue-actions {
  display: flex;
  gap: 12px;
  margin-top: 20px;
}

.no-issues {
  text-align: center;
  padding: 60px 20px;
  background: #f9fafb;
  border-radius: 12px;
}

.no-issues .empty-icon {
  font-size: 3rem;
  margin-bottom: 16px;
}

.no-issues h3 {
  font-size: 1.5rem;
  font-weight: 600;
  color: #1a1a1a;
  margin-bottom: 8px;
}

.no-issues p {
  color: #666;
  margin-bottom: 20px;
  max-width: 400px;
  margin-left: auto;
  margin-right: auto;
}

.primary-btn, .secondary-btn, .danger-btn {
  padding: 10px 20px;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  border: none;
}

.primary-btn {
  background: #16a342;
  color: white;
}

.primary-btn:hover {
  background: #15803d;
}

.secondary-btn {
  background: white;
  border: 1px solid #d1d5db;
  color: #374151;
}

.secondary-btn:hover {
  background: #f3f4f6;
}

.danger-btn {
  background: white;
  border: 1px solid #dc2626;
  color: #dc2626;
}

.danger-btn:hover {
  background: #fef2f2;
}

@media (max-width: 768px) {
  .support-container {
    grid-template-columns: 1fr;
  }

  .issue-card {
    padding: 16px;
  }

  .issue-header {
    flex-direction: column;
    gap: 8px;
  }

  .issue-meta {
    flex-direction: column;
    gap: 8px;
  }
}
</style>