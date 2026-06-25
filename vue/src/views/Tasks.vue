<template>
  <div class="tasks-page">
    <div class="page-header">
      <h2>待办任务</h2>
      <el-button type="primary" @click="showExportModal = true">
        导出任务
      </el-button>
    </div>

    <div class="filter-bar">
      <el-select v-model="filterStatus" placeholder="按状态筛选">
        <el-option label="全部" value="" />
        <el-option label="待处理" value="pending" />
        <el-option label="进行中" value="in_progress" />
        <el-option label="已完成" value="done" />
        <el-option label="已取消" value="cancelled" />
      </el-select>
      <el-select v-model="filterPriority" placeholder="按优先级筛选">
        <el-option label="全部" value="" />
        <el-option label="高" value="high" />
        <el-option label="中" value="medium" />
        <el-option label="低" value="low" />
      </el-select>
      <el-input v-model="searchKeyword" placeholder="搜索任务名称" />
    </div>

    <el-card>
      <h3>任务列表</h3>
      <el-table :data="filteredTasks" border>
        <el-table-column prop="title" label="任务名称" />
        <el-table-column prop="assignee_name" label="负责人" />
        <el-table-column prop="due_date" label="截止日期" width="180">
          <template #default="scope">
            {{ formatDateTime(scope.row.due_date) }}
          </template>
        </el-table-column>
        <el-table-column prop="priority" label="优先级">
          <template #default="scope">
            <el-tag :type="getPriorityType(scope.row.priority)">
              {{ getPriorityText(scope.row.priority) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态">
          <template #default="scope">
            <el-tag :type="getStatusType(scope.row.status)">
              {{ getStatusText(scope.row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="meeting_title" label="来源会议" />
        <el-table-column label="操作">
          <template #default="scope">
            <el-button size="small" @click="editTask(scope.row)">编辑</el-button>
            <el-button size="small" @click="updateStatus(scope.row, 'done')" v-if="scope.row.status !== 'done'">完成</el-button>
            <el-button size="small" type="danger" @click="deleteTask(scope.row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="showEditModal" title="编辑任务">
      <el-form :model="editForm">
        <el-form-item label="任务名称">
          <el-input v-model="editForm.title" />
        </el-form-item>
        <el-form-item label="任务描述">
          <el-input v-model="editForm.description" type="textarea" />
        </el-form-item>
        <el-form-item label="负责人">
          <el-input v-model="editForm.assignee_name" />
        </el-form-item>
        <el-form-item label="截止日期">
          <el-date-picker v-model="editForm.due_date" type="date" />
        </el-form-item>
        <el-form-item label="优先级">
          <el-select v-model="editForm.priority">
            <el-option label="高" value="high" />
            <el-option label="中" value="medium" />
            <el-option label="低" value="low" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="editForm.status">
            <el-option label="待处理" value="pending" />
            <el-option label="进行中" value="in_progress" />
            <el-option label="已完成" value="done" />
            <el-option label="已取消" value="cancelled" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditModal = false">取消</el-button>
        <el-button type="primary" @click="saveTask">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog :visible.sync="showExportModal" title="导出任务">
      <el-form :model="exportForm">
        <el-form-item label="导出格式">
          <el-select v-model="exportForm.format">
            <el-option label="JSON" value="json" />
            <el-option label="CSV" value="csv" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showExportModal = false">取消</el-button>
        <el-button type="primary" @click="handleExport">导出</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { getTasks, updateTask, deleteTask as deleteTaskApi, exportTasks } from '@/services/tasks'

const tasks = ref([])
const filterStatus = ref('')
const filterPriority = ref('')
const searchKeyword = ref('')
const showEditModal = ref(false)
const showExportModal = ref(false)
const currentTaskId = ref(null)

const editForm = ref({
  title: '',
  description: '',
  assignee_name: '',
  due_date: '',
  priority: 'medium',
  status: 'pending'
})

const exportForm = ref({
  format: 'json'
})

const filteredTasks = computed(() => {
  return tasks.value.filter(task => {
    const matchStatus = !filterStatus.value || task.status === filterStatus.value
    const matchPriority = !filterPriority.value || task.priority === filterPriority.value
    const matchKeyword = !searchKeyword.value || task.title.toLowerCase().includes(searchKeyword.value.toLowerCase())
    return matchStatus && matchPriority && matchKeyword
  })
})

onMounted(() => {
  loadTasks()
})

async function loadTasks() {
  try {
    const res = await getTasks()
    tasks.value = res.data?.items || []
  } catch (error) {
    console.error('Failed to load tasks:', error)
  }
}

function editTask(row) {
  currentTaskId.value = row.task_id
  editForm.value = {
    title: row.title,
    description: row.description || '',
    assignee_name: row.assignee_name || '',
    due_date: row.due_date || '',
    priority: row.priority || 'medium',
    status: row.status || 'pending'
  }
  showEditModal.value = true
}

async function saveTask() {
  if (!currentTaskId.value) return
  
  const data = {
    ...editForm.value,
    due_date: editForm.value.due_date || undefined
  }
  
  try {
    await updateTask(currentTaskId.value, data)
    showEditModal.value = false
    loadTasks()
    alert('任务已更新')
  } catch (error) {
    console.error('Failed to update task:', error)
    alert('更新失败')
  }
}

async function updateStatus(row, status) {
  try {
    await updateTask(row.task_id, { status })
    loadTasks()
    alert('状态已更新')
  } catch (error) {
    console.error('Failed to update status:', error)
    alert('更新失败')
  }
}

async function deleteTask(row) {
  if (!confirm('确定要删除这个任务吗？')) return
  
  try {
    await deleteTaskApi(row.task_id)
    loadTasks()
    alert('删除成功')
  } catch (error) {
    console.error('Failed to delete task:', error)
    alert('删除失败')
  }
}

async function handleExport() {
  try {
    const res = await exportTasks({ format: exportForm.value.format })
    const dataStr = JSON.stringify(res.data, null, 2)
    const blob = new Blob([dataStr], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `tasks_export_${Date.now()}.json`
    a.click()
    URL.revokeObjectURL(url)
    showExportModal.value = false
  } catch (error) {
    console.error('Failed to export tasks:', error)
    alert('导出失败')
  }
}

function getPriorityType(priority) {
  const types = {
    high: 'danger',
    medium: 'warning',
    low: 'info'
  }
  return types[priority] || 'info'
}

function getPriorityText(priority) {
  const texts = {
    high: '高',
    medium: '中',
    low: '低'
  }
  return texts[priority] || priority
}

function getStatusType(status) {
  const types = {
    pending: 'info',
    in_progress: 'warning',
    done: 'success',
    cancelled: 'danger'
  }
  return types[status] || 'info'
}

function getStatusText(status) {
  const texts = {
    pending: '待处理',
    in_progress: '进行中',
    done: '已完成',
    cancelled: '已取消'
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
</script>

<style scoped>
.tasks-page {
  padding: 24px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.filter-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
}

.filter-bar .el-select {
  width: 140px;
}

.filter-bar .el-input {
  width: 200px;
}
</style>
