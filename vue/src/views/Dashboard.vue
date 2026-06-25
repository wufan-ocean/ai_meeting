<template>
  <div class="dashboard">
    <h2>欢迎回来</h2>
    <p class="subtitle">查看您的会议数据概览</p>
    
    <div class="stats-grid">
      <el-card class="stat-card">
        <div class="stat-icon blue">
          <component :is="icons.Headphones" />
        </div>
        <div class="stat-info">
          <div class="stat-value">{{ stats.audioCount }}</div>
          <div class="stat-label">音频文件</div>
        </div>
      </el-card>
      <el-card class="stat-card">
        <div class="stat-icon green">
          <component :is="icons.FileText" />
        </div>
        <div class="stat-info">
          <div class="stat-value">{{ stats.minutesCount }}</div>
          <div class="stat-label">会议纪要</div>
        </div>
      </el-card>
      <el-card class="stat-card">
        <div class="stat-icon orange">
          <component :is="icons.CheckSquare" />
        </div>
        <div class="stat-info">
          <div class="stat-value">{{ stats.taskCount }}</div>
          <div class="stat-label">待办任务</div>
        </div>
      </el-card>
      <el-card class="stat-card">
        <div class="stat-icon purple">
          <component :is="icons.User" />
        </div>
        <div class="stat-info">
          <div class="stat-value">{{ stats.voiceprintCount }}</div>
          <div class="stat-label">声纹数量</div>
        </div>
      </el-card>
    </div>

    <div class="recent-section">
      <h3>最近的会议纪要</h3>
      <el-table :data="recentMinutes" border>
        <el-table-column prop="meeting_title" label="会议标题" />
        <el-table-column prop="meeting_date" label="会议日期" width="180">
          <template #default="scope">
            {{ formatDateTime(scope.row.meeting_date) }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态">
          <template #default="scope">
            <el-tag :type="getStatusType(scope.row.status)">
              {{ getStatusText(scope.row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="scope">
            {{ formatDateTime(scope.row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作">
          <template #default="scope">
            <el-button size="small" @click="viewMinutes(scope.row)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="pagination.currentPage"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @current-change="handlePageChange"
          @size-change="handleSizeChange"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getMinutesList } from '@/services/minutes'
import { getAudioFiles } from '@/services/files'
import { getTasks } from '@/services/tasks'
import { getVoiceprints } from '@/services/voiceprints'
import * as icons from 'lucide-vue-next'

const router = useRouter()

const stats = ref({
  audioCount: 0,
  minutesCount: 0,
  taskCount: 0,
  voiceprintCount: 0
})

const recentMinutes = ref([])

const pagination = ref({
  currentPage: 1,
  pageSize: 10,
  total: 0
})

onMounted(() => {
  console.log('[Dashboard] onMounted, calling loadStats()')
  loadStats()
  loadRecentMinutes()
})

async function loadStats() {
  try {
    console.log('[Dashboard] loadStats() started')
    console.log('[Dashboard] Token from localStorage:', localStorage.getItem('meeting_token') ? '存在' : '不存在')
    const [audioRes, minutesRes, tasksRes, voiceprintsRes] = await Promise.all([
      getAudioFiles({ page_size: 1 }),
      getMinutesList({ page_size: 1 }),
      getTasks({ page_size: 1 }),
      getVoiceprints({ page_size: 1 })
    ])
    
    stats.value = {
      audioCount: audioRes.data?.total || 0,
      minutesCount: minutesRes.data?.total || 0,
      taskCount: tasksRes.data?.total || 0,
      voiceprintCount: voiceprintsRes.data?.total || 0
    }
  } catch (error) {
    console.error('[Dashboard] Failed to load stats:', error)
  }
}

async function loadRecentMinutes() {
  try {
    const res = await getMinutesList({
      page: pagination.value.currentPage,
      page_size: pagination.value.pageSize
    })
    recentMinutes.value = res.data?.items || []
    pagination.value.total = res.data?.total || 0
  } catch (error) {
    console.error('Failed to load recent minutes:', error)
  }
}

function handlePageChange(page) {
  pagination.value.currentPage = page
  loadRecentMinutes()
}

function handleSizeChange(size) {
  pagination.value.pageSize = size
  pagination.value.currentPage = 1
  loadRecentMinutes()
}

function getStatusType(status) {
  const types = {
    completed: 'success',
    processing: 'warning',
    pending: 'info',
    failed: 'danger'
  }
  return types[status] || 'info'
}

function getStatusText(status) {
  const texts = {
    completed: '已完成',
    processing: '处理中',
    pending: '待处理',
    failed: '失败'
  }
  return texts[status] || status
}

function formatDateTime(dateString) {
  if (!dateString) return '-'
  try {
    const date = new Date(dateString)
    const year = date.getFullYear()
    const month = String(date.getMonth() + 1).padStart(2, '0')
    const day = String(date.getDate()).padStart(2, '0')
    const hours = String(date.getHours()).padStart(2, '0')
    const minutes = String(date.getMinutes()).padStart(2, '0')
    const seconds = String(date.getSeconds()).padStart(2, '0')
    return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`
  } catch (error) {
    console.error('时间格式化失败:', error)
    return dateString
  }
}

function viewMinutes(row) {
  router.push({ name: 'Minutes', query: { id: row.minutes_id } })
}
</script>

<style scoped>
.dashboard {
  padding: 24px;
}

.subtitle {
  color: #888;
  margin-bottom: 24px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
  margin-bottom: 32px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
}

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  color: white;
}

.stat-icon.blue {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.stat-icon.green {
  background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
}

.stat-icon.orange {
  background: linear-gradient(135deg, #fc4a1a 0%, #f7b733 100%);
}

.stat-icon.purple {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #2c3e50;
}

.stat-label {
  color: #888;
  font-size: 13px;
}

.recent-section {
  background: white;
  padding: 24px;
  border-radius: 12px;
}

.recent-section h3 {
  margin-bottom: 20px;
  color: #2c3e50;
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
