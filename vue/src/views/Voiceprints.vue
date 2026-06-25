<template>
  <div class="voiceprints-page">
    <div class="page-header">
      <h2>声纹管理</h2>
    </div>

    <el-card>
      <el-table :data="voiceprints" border v-loading="loading">
        <el-table-column prop="speaker_name" label="姓名" />
        <el-table-column prop="speaker_label" label="工号" />
        <el-table-column prop="status" label="状态">
          <template #default="scope">
            <el-tag :type="getStatusType(scope.row.status)">
              {{ getStatusText(scope.row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="注册时间">
          <template #default="scope">
            {{ formatTime(scope.row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column v-if="isAdmin" label="操作" width="150">
          <template #default="scope">
            <el-button size="small" type="danger" @click="handleDelete(scope.row)">
              删除
            </el-button>
          </template>
        </el-table-column>
        <template #empty>
          <div class="empty-state">
            <p>暂无声纹数据</p>
            <p class="tip">用户可通过移动端声纹注册功能录入声纹</p>
          </div>
        </template>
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
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { getVoiceprints, deleteVoiceprint } from '@/services/voiceprints'
import { useAuthStore } from '@/stores/auth'
import { ElMessage, ElMessageBox } from 'element-plus'

const authStore = useAuthStore()
const voiceprints = ref([])
const loading = ref(false)

const pagination = ref({
  currentPage: 1,
  pageSize: 10,
  total: 0
})

const isAdmin = computed(() => {
  return authStore.user?.role === 'admin' || authStore.user?.username === 'admin'
})

onMounted(() => {
  loadVoiceprints()
})

async function loadVoiceprints() {
  loading.value = true
  try {
    const res = await getVoiceprints({
      page: pagination.value.currentPage,
      page_size: pagination.value.pageSize
    })
    voiceprints.value = res.data?.items || []
    pagination.value.total = res.data?.total || 0
  } catch (error) {
    console.error('Failed to load voiceprints:', error)
    ElMessage.error('加载声纹列表失败')
  } finally {
    loading.value = false
  }
}

function handlePageChange(page) {
  pagination.value.currentPage = page
  loadVoiceprints()
}

function handleSizeChange(size) {
  pagination.value.pageSize = size
  pagination.value.currentPage = 1
  loadVoiceprints()
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(
      `确定要删除声纹"${row.speaker_name}"吗？`,
      '确认删除',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await deleteVoiceprint(row.voiceprint_id)
    ElMessage.success('删除成功')
    loadVoiceprints()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to delete voiceprint:', error)
      ElMessage.error('删除失败')
    }
  }
}

function getStatusType(status) {
  const types = {
    registered: 'success',
    pending: 'warning',
    failed: 'danger'
  }
  return types[status] || 'info'
}

function getStatusText(status) {
  const texts = {
    registered: '已注册',
    pending: '待注册',
    failed: '失败'
  }
  return texts[status] || status
}

function formatTime(timeStr) {
  if (!timeStr) return '-'
  try {
    const date = new Date(timeStr)
    const year = date.getFullYear()
    const month = String(date.getMonth() + 1).padStart(2, '0')
    const day = String(date.getDate()).padStart(2, '0')
    const hours = String(date.getHours()).padStart(2, '0')
    const minutes = String(date.getMinutes()).padStart(2, '0')
    const seconds = String(date.getSeconds()).padStart(2, '0')
    return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`
  } catch (error) {
    console.error('时间格式化失败:', error)
    return timeStr
  }
}
</script>

<style scoped>
.voiceprints-page {
  padding: 24px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-header h2 {
  margin: 0;
}

.empty-state {
  padding: 40px 0;
  text-align: center;
}

.empty-state p {
  margin: 8px 0;
}

.empty-state .tip {
  font-size: 13px;
  color: #c0c4cc;
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
