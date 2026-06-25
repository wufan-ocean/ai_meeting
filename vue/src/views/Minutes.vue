<template>
  <div class="minutes-page">
    <div class="page-header">
      <h2>会议纪要</h2>
    </div>

    <el-card>
      <h3>会议纪要列表</h3>
      <el-table :data="minutesList" border>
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
        <el-table-column prop="llm_model" label="生成模型" />
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="scope">
            {{ formatDateTime(scope.row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作">
          <template #default="scope">
            <el-button size="small" @click="viewMinutes(scope.row)">查看纪要</el-button>
            <el-button 
              size="small" 
              :type="scope.row.has_tasks ? 'success' : 'primary'"
              @click="openTaskDialog(scope.row)">
              {{ scope.row.has_tasks ? '查看任务' : '提取任务' }}
            </el-button>
            <el-button size="small" type="danger" @click="deleteMinutes(scope.row)">删除</el-button>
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
    </el-card>

    <el-dialog v-model="showDetailModal" title="会议纪要详情" width="800px">
      <div v-if="currentMinutes" class="minutes-detail" id="minutes-print-content">
        <div class="minutes-header">
          <h3>{{ currentMinutes.meeting_title }}</h3>
          <p>会议日期：{{ formatDateTime(currentMinutes.meeting_date) }}</p>
          <p>状态：{{ getStatusText(currentMinutes.status) }}</p>
          <p>生成模型：{{ currentMinutes.llm_model }}</p>
        </div>
        <div class="sections-container">
          <div v-if="currentMinutes.sections && currentMinutes.sections.length > 0">
            <div v-for="section in currentMinutes.sections" :key="section.section_id" class="section-item">
              <h4>{{ section.title }}</h4>
              <div class="section-content markdown-body" v-html="renderMarkdown(section.content)"></div>
            </div>
          </div>
          <div v-else class="empty-message">
            暂无分段内容
          </div>
        </div>
      </div>
      <template #footer>
        <el-button type="primary" @click="printMinutesToPDF">打印为PDF</el-button>
        <el-button @click="showDetailModal = false">关闭</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showTaskDialog" title="待办任务列表" width="95%" style="max-width: 1800px; top: 5vh;">
      <div v-if="currentMinutes" class="task-dialog-header">
        <h4>会议：{{ currentMinutes.meeting_title }}</h4>
        <el-button type="primary" @click="handleExtractTasks" :loading="isExtractingTasks" :disabled="isExtractingTasks || taskList.length > 0 || isSelectionMode">
          {{ isExtractingTasks ? '提取中...' : (taskList.length > 0 ? '已提取任务' : '提取任务') }}
        </el-button>
      </div>
      
      <div id="tasks-print-content" style="max-height: 80vh; overflow-y: auto;">
        <el-table :data="taskList" border style="margin-top: 16px" v-loading="taskLoading">
          <el-table-column v-if="isSelectionMode" type="index" width="60" label="选择" align="center">
            <template #default="scope">
              <el-checkbox 
                :model-value="isTaskSelected(scope.row.task_id)"
                :disabled="scope.row.published_to_dangze"
                @change="toggleTaskSelection(scope.row)"
              />
            </template>
          </el-table-column>
          <el-table-column prop="title" label="任务名称" min-width="200" />
          <el-table-column prop="accountable" label="当责人(A)" width="100" />
          <el-table-column prop="assignee_name" label="执行人(R)" width="100" />
          <el-table-column prop="consulted" label="咨询对象(C)" width="150">
            <template #default="scope">
              {{ formatListField(scope.row.consulted) }}
            </template>
          </el-table-column>
          <el-table-column prop="informed" label="知会人员(I)" width="150">
            <template #default="scope">
              {{ formatListField(scope.row.informed) }}
            </template>
          </el-table-column>
          <el-table-column prop="planned_start" label="计划开始" width="180">
            <template #default="scope">
              {{ formatDateTime(scope.row.planned_start) }}
            </template>
          </el-table-column>
          <el-table-column prop="due_date" label="截止日期" width="180">
            <template #default="scope">
              {{ formatDateTime(scope.row.due_date) }}
            </template>
          </el-table-column>
          <el-table-column prop="priority" label="优先级" width="80">
            <template #default="scope">
              <el-tag :type="getPriorityType(scope.row.priority)" size="small">
                {{ getPriorityText(scope.row.priority) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="90">
            <template #default="scope">
              <el-tag :type="getTaskStatusType(scope.row.status)">
                {{ getTaskStatusText(scope.row.status) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="发布状态" width="100">
            <template #default="scope">
              <el-tag v-if="scope.row.published_to_dangze" type="success" size="small">已发布</el-tag>
              <el-tag v-else type="info" size="small">未发布</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="280">
            <template #default="scope">
              <el-button size="small" @click="editTask(scope.row)" :disabled="scope.row.published_to_dangze || isSelectionMode">编辑</el-button>
              <el-button 
                v-if="isAdmin"
                size="small" 
                type="success" 
                @click="publishTaskToDangze(scope.row)"
                :disabled="scope.row.published_to_dangze || isSelectionMode">
                {{ scope.row.published_to_dangze ? '已发布' : '发布' }}
              </el-button>
              <el-button size="small" type="danger" @click="deleteTask(scope.row)" :disabled="isSelectionMode">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
        
        <div class="pagination-wrapper">
          <el-pagination
            v-model:current-page="taskPagination.currentPage"
            v-model:page-size="taskPagination.pageSize"
            :page-sizes="[10, 20, 50, 100]"
            :total="taskPagination.total"
            layout="total, sizes, prev, pager, next, jumper"
            @current-change="handleTaskPageChange"
            @size-change="handleTaskSizeChange"
          />
        </div>
        
        <div v-if="!taskLoading && taskList.length === 0" class="empty-tasks">
          <p>暂无任务</p>
          <p class="tip">点击上方"提取任务"按钮从会议纪要中提取待办事项</p>
        </div>
        
        <div v-if="isSelectionMode && selectedTasks.length > 0" style="margin-top: 16px; padding: 12px; background: #f0f9ff; border-radius: 4px; border: 1px solid #409eff;">
          <span style="color: #409eff;">已选择 {{ selectedTasks.length }} 个任务</span>
        </div>
      </div>
      <template #footer>
        <el-button type="primary" @click="printTasksToPDF" :disabled="isSelectionMode">打印为PDF</el-button>
        <el-button v-if="isAdmin && !isSelectionMode" type="warning" @click="toggleSelectionMode" :disabled="taskList.length === 0 || taskList.every(t => t.published_to_dangze)">
          多选并一键发送
        </el-button>
        <template v-else-if="isAdmin">
          <el-button @click="toggleSelectionMode">取消选择</el-button>
          <el-button type="success" @click="publishSelectedTasks" :loading="isPublishing" :disabled="selectedTasks.length === 0">
            确认发布选中的 {{ selectedTasks.length }} 个任务
          </el-button>
        </template>
        <el-button @click="showTaskDialog = false">关闭</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showEditTaskDialog" title="编辑任务" width="700px">
      <el-form :model="editingTask" label-width="100px">
        <el-form-item label="任务名称">
          <el-input v-model="editingTask.title" />
        </el-form-item>
        <el-form-item label="当责人(A)">
          <el-input v-model="editingTask.accountable" placeholder="最终负责人" />
        </el-form-item>
        <el-form-item label="执行人(R)">
          <el-input v-model="editingTask.assignee_name" placeholder="关键执行人" />
        </el-form-item>
        <el-form-item label="咨询对象(C)">
          <el-input v-model="editingTask.consulted" placeholder="咨询对象，多个用逗号分隔" />
        </el-form-item>
        <el-form-item label="知会人员(I)">
          <el-input v-model="editingTask.informed" placeholder="知会人员，多个用逗号分隔" />
        </el-form-item>
        <el-form-item label="计划开始">
          <el-date-picker v-model="editingTask.planned_start" type="date" placeholder="选择日期" style="width: 100%" />
        </el-form-item>
        <el-form-item label="截止日期">
          <el-date-picker v-model="editingTask.due_date" type="date" placeholder="选择日期" style="width: 100%" />
        </el-form-item>
        <el-form-item label="优先级">
          <el-select v-model="editingTask.priority" style="width: 100%">
            <el-option label="低" value="low" />
            <el-option label="中" value="medium" />
            <el-option label="高" value="high" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="editingTask.status" style="width: 100%">
            <el-option label="待处理" value="pending" />
            <el-option label="进行中" value="in_progress" />
            <el-option label="已完成" value="done" />
            <el-option label="已取消" value="cancelled" />
          </el-select>
        </el-form-item>
        <el-form-item label="交付物">
          <el-input v-model="editingTask.deliverable" type="textarea" :rows="2" placeholder="具体交付成果及标准" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="editingTask.description" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditTaskDialog = false">取消</el-button>
        <el-button type="primary" @click="saveTask">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showDangzeLoginDialog" title="登录当责系统" width="400px">
      <div class="dangze-login-form">
        <p style="margin-bottom: 16px; color: #666;">发布任务需要先登录当责系统</p>
        <div class="captcha-section" style="display: flex; gap: 10px; margin-bottom: 16px;">
          <img v-if="dangzeCaptchaImage" :src="dangzeCaptchaImage" alt="验证码" style="height: 40px; border-radius: 4px;" />
          <el-button @click="refreshDangzeCaptcha" :loading="dangzeLoginLoading">刷新</el-button>
        </div>
        <el-input 
          v-model="dangzeCaptchaCode" 
          placeholder="请输入验证码"
          @keyup.enter="handleDangzeLogin"
          style="margin-bottom: 16px;"
        />
        <p v-if="dangzeLoginError" style="color: #f56c6c; font-size: 12px; margin-bottom: 8px;">{{ dangzeLoginError }}</p>
      </div>
      <template #footer>
        <el-button @click="showDangzeLoginDialog = false">取消</el-button>
        <el-button type="primary" @click="handleDangzeLogin" :loading="dangzeLoginLoading">登录</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import { getMinutesList, getMinutes, deleteMinutes as deleteMinutesApi } from '@/services/minutes'
import { generateTasks, getTasks, getTask, updateTask, deleteTask as deleteTaskApi } from '@/services/tasks'
import { publishDangzeTask, getDangzeToken, getCaptcha, loginDangze, setDangzeToken, clearDangzeToken } from '@/services/dangze'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()

// 权限控制：只有特定账号才能看到发布按钮
const ADMIN_USERNAMES = ['zpkj', 'admin'] // admin 是测试管理员账号

const isAdmin = computed(() => {
  const user = authStore.user
  if (!user) return false
  return ADMIN_USERNAMES.includes(user.username)
})

marked.setOptions({
  breaks: true,
  gfm: true
})

function renderMarkdown(content) {
  if (!content) return ''
  try {
    return marked.parse(content)
  } catch (error) {
    console.error('Markdown解析失败:', error)
    return content
  }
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

const showDangzeLoginDialog = ref(false)
const dangzeCaptchaImage = ref('')
const dangzeCaptchaCode = ref('')
const dangzeCaptchaKey = ref('')
const dangzeLoginLoading = ref(false)
const dangzeLoginError = ref('')
const pendingPublishTask = ref(null)
const pendingPublishAll = ref(false)

const PUBLISHED_TASKS_KEY = 'dangze_published_tasks'

function getPublishedTaskIds() {
  const stored = localStorage.getItem(PUBLISHED_TASKS_KEY)
  return stored ? JSON.parse(stored) : []
}

function addPublishedTaskId(taskId) {
  const ids = getPublishedTaskIds()
  if (!ids.includes(taskId)) {
    ids.push(taskId)
    localStorage.setItem(PUBLISHED_TASKS_KEY, JSON.stringify(ids))
  }
}

function isTaskPublished(taskId) {
  return getPublishedTaskIds().includes(taskId)
}

function restorePublishedStatus(taskList) {
  const publishedIds = getPublishedTaskIds()
  taskList.forEach(task => {
    if (publishedIds.includes(task.task_id)) {
      task.published_to_dangze = true
    }
  })
}

function toggleSelectionMode() {
  isSelectionMode.value = !isSelectionMode.value
  if (!isSelectionMode.value) {
    selectedTasks.value = []
  }
}

function toggleTaskSelection(task) {
  if (task.published_to_dangze) {
    ElMessage.warning('该任务已发布，不能选择')
    return
  }
  
  const index = selectedTasks.value.indexOf(task.task_id)
  if (index > -1) {
    selectedTasks.value.splice(index, 1)
  } else {
    selectedTasks.value.push(task.task_id)
  }
}

function isTaskSelected(taskId) {
  return selectedTasks.value.includes(taskId)
}

const minutesList = ref([])
const showDetailModal = ref(false)
const currentMinutes = ref(null)

const pagination = ref({
  currentPage: 1,
  pageSize: 10,
  total: 0
})

const showTaskDialog = ref(false)
const showEditTaskDialog = ref(false)
const taskList = ref([])
const taskLoading = ref(false)
const isExtractingTasks = ref(false)
const isPublishing = ref(false)

const taskPagination = ref({
  currentPage: 1,
  pageSize: 10,
  total: 0
})

const isSelectionMode = ref(false)
const selectedTasks = ref([])
const pendingPublishSelected = ref(false)
const editingTask = ref({
  title: '',
  accountable: '',
  assignee_name: '',
  consulted: '',
  informed: '',
  planned_start: '',
  due_date: '',
  priority: 'medium',
  status: 'pending',
  deliverable: '',
  description: ''
})
const editingTaskId = ref(null)

onMounted(() => {
  loadMinutesList()
})

async function loadMinutesList() {
  try {
    const res = await getMinutesList({
      page: pagination.value.currentPage,
      page_size: pagination.value.pageSize
    })
    const items = res.data?.items || []
    pagination.value.total = res.data?.total || 0
    
    const itemsWithTasks = await Promise.all(
      items.map(async (item) => {
        try {
          const taskRes = await getTasks({ minutes_id: item.minutes_id })
          item.has_tasks = (taskRes.data?.total || 0) > 0
        } catch {
          item.has_tasks = false
        }
        return item
      })
    )
    
    minutesList.value = itemsWithTasks
  } catch (error) {
    console.error('Failed to load minutes:', error)
  }
}

function handlePageChange(page) {
  pagination.value.currentPage = page
  loadMinutesList()
}

function handleSizeChange(size) {
  pagination.value.pageSize = size
  pagination.value.currentPage = 1
  loadMinutesList()
}

async function viewMinutes(row) {
  try {
    const res = await getMinutes(row.minutes_id)
    currentMinutes.value = res.data
    showDetailModal.value = true
  } catch (error) {
    console.error('Failed to load minutes detail:', error)
    ElMessage.error('加载详情失败')
  }
}

async function openTaskDialog(row) {
  try {
    taskPagination.value.currentPage = 1
    taskPagination.value.pageSize = 10
    const res = await getMinutes(row.minutes_id)
    currentMinutes.value = res.data
    showTaskDialog.value = true
    await loadTaskList(row.minutes_id)
  } catch (error) {
    console.error('Failed to load minutes:', error)
    ElMessage.error('加载会议信息失败')
  }
}

async function loadTaskList(minutesId) {
  taskLoading.value = true
  try {
    const res = await getTasks({
      minutes_id: minutesId,
      page: taskPagination.value.currentPage,
      page_size: taskPagination.value.pageSize
    })
    taskList.value = res.data?.items || []
    taskPagination.value.total = res.data?.total || 0
    restorePublishedStatus(taskList.value)
  } catch (error) {
    console.error('Failed to load tasks:', error)
    ElMessage.error('加载任务列表失败')
    taskList.value = []
  } finally {
    taskLoading.value = false
  }
}

function handleTaskPageChange(page) {
  taskPagination.value.currentPage = page
  if (currentMinutes.value) {
    loadTaskList(currentMinutes.value.minutes_id)
  }
}

function handleTaskSizeChange(size) {
  taskPagination.value.pageSize = size
  taskPagination.value.currentPage = 1
  if (currentMinutes.value) {
    loadTaskList(currentMinutes.value.minutes_id)
  }
}

async function handleExtractTasks() {
  if (!currentMinutes.value) return
  
  if (isExtractingTasks.value) {
    ElMessage.warning('任务正在提取中，请稍候...')
    return
  }
  
  if (taskList.value.length > 0) {
    if (!confirm('该会议纪要已有任务，再次提取会新增任务。确定要继续吗？')) {
      return
    }
  }
  
  isExtractingTasks.value = true
  
  try {
    taskLoading.value = true
    await generateTasks(currentMinutes.value.minutes_id)
    ElMessage.success('任务提取成功！')
    await loadTaskList(currentMinutes.value.minutes_id)
    const row = minutesList.value.find(m => m.minutes_id === currentMinutes.value.minutes_id)
    if (row) row.has_tasks = true
  } catch (error) {
    console.error('Failed to extract tasks:', error)
    let errorMsg = '提取任务失败'
    
    if (error.response?.data?.detail) {
      const detail = error.response.data.detail
      if (typeof detail === 'string') {
        errorMsg = detail
      } else if (typeof detail === 'object') {
        errorMsg = detail.message || detail.error || JSON.stringify(detail)
      } else {
        errorMsg = JSON.stringify(detail)
      }
    } else if (error.response?.data?.message) {
      errorMsg = error.response.data.message
    } else if (error.response?.data?.error) {
      errorMsg = error.response.data.error
    } else if (error.message) {
      errorMsg = error.message
    }
    
    if (errorMsg.includes('audio') || errorMsg.includes('时长') || errorMsg.includes('short')) {
      errorMsg = '音频时长过短，无法提取任务。请使用更长的会议音频（建议至少5分钟）。'
    } else if (errorMsg.includes('simple') || errorMsg.includes('简单') || errorMsg.includes('内容不足')) {
      errorMsg = '会议内容太简单或任务信息太少，无法提取有效的待办任务。'
    } else if (errorMsg.includes('no task') || errorMsg.includes('没有任务') || errorMsg.includes('无法识别')) {
      errorMsg = '未能从会议内容中识别出具体的待办任务。请确保会议纪要包含明确的任务信息（如负责人、截止日期等）。'
    }
    
    ElMessage.error(errorMsg)
  } finally {
    taskLoading.value = false
    isExtractingTasks.value = false
  }
}

function editTask(task) {
  editingTaskId.value = task.task_id
  editingTask.value = {
    title: task.title || '',
    accountable: task.accountable || '',
    assignee_name: task.assignee_name || '',
    consulted: Array.isArray(task.consulted) ? task.consulted.join(', ') : (task.consulted || ''),
    informed: Array.isArray(task.informed) ? task.informed.join(', ') : (task.informed || ''),
    planned_start: task.planned_start || null,
    due_date: task.due_date || null,
    priority: task.priority || 'medium',
    status: task.status || 'pending',
    deliverable: task.deliverable || '',
    description: task.description || ''
  }
  showEditTaskDialog.value = true
}

async function saveTask() {
  if (!editingTaskId.value) return
  
  const formatDate = (date) => {
    if (!date) return null
    if (typeof date === 'string') return date
    const d = new Date(date)
    const year = d.getFullYear()
    const month = String(d.getMonth() + 1).padStart(2, '0')
    const day = String(d.getDate()).padStart(2, '0')
    return `${year}-${month}-${day}`
  }
  
  const taskData = {
    ...editingTask.value,
    consulted: editingTask.value.consulted ? editingTask.value.consulted.split(',').map(s => s.trim()).filter(Boolean) : [],
    informed: editingTask.value.informed ? editingTask.value.informed.split(',').map(s => s.trim()).filter(Boolean) : [],
    planned_start: formatDate(editingTask.value.planned_start),
    due_date: formatDate(editingTask.value.due_date)
  }
  
  try {
    await updateTask(editingTaskId.value, taskData)
    ElMessage.success('任务保存成功')
    showEditTaskDialog.value = false
    const taskRes = await getTask(editingTaskId.value)
    console.log('getTask response:', JSON.stringify(taskRes.data, null, 2))
    const updatedTask = taskRes.data?.data || taskRes.data
    console.log('updatedTask:', JSON.stringify(updatedTask, null, 2))
    if (updatedTask) {
      const index = taskList.value.findIndex(t => t.task_id === editingTaskId.value)
      console.log('index:', index, 'task_id:', editingTaskId.value)
      if (index !== -1) {
        taskList.value[index] = { ...taskList.value[index], ...updatedTask }
        console.log('taskList after update:', JSON.stringify(taskList.value[index], null, 2))
      }
    }
  } catch (error) {
    console.error('Failed to save task:', error)
    ElMessage.error('保存任务失败')
  }
}

async function deleteTask(task) {
  if (!confirm(`确定要删除任务"${task.title}"吗？`)) return
  
  try {
    await deleteTaskApi(task.task_id)
    ElMessage.success('任务删除成功')
    await loadTaskList(currentMinutes.value.minutes_id)
    const remainingTasks = taskList.value.filter(t => t.task_id !== task.task_id)
    const row = minutesList.value.find(m => m.minutes_id === currentMinutes.value.minutes_id)
    if (row) row.has_tasks = remainingTasks.length > 0
  } catch (error) {
    console.error('Failed to delete task:', error)
    ElMessage.error('删除任务失败')
  }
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

function getPriorityType(priority) {
  const types = {
    low: 'info',
    medium: 'warning',
    high: 'danger'
  }
  return types[priority] || 'info'
}

function getPriorityText(priority) {
  const texts = {
    low: '低',
    medium: '中',
    high: '高'
  }
  return texts[priority] || priority
}

function getTaskStatusType(status) {
  const types = {
    pending: 'info',
    in_progress: 'warning',
    done: 'success',
    cancelled: 'info'
  }
  return types[status] || 'info'
}

function getTaskStatusText(status) {
  const texts = {
    pending: '待处理',
    in_progress: '进行中',
    done: '已完成',
    cancelled: '已取消'
  }
  return texts[status] || status
}

function formatListField(value) {
  if (!value) return '-'
  if (Array.isArray(value)) {
    return value.join(', ') || '-'
  }
  return String(value)
}

async function deleteMinutes(row) {
  if (!confirm(`确定要删除会议纪要"${row.meeting_title}"吗？`)) return
  
  try {
    await deleteMinutesApi(row.minutes_id)
    ElMessage.success('删除成功')
    await loadMinutesList()
  } catch (error) {
    console.error('Failed to delete minutes:', error)
    let errorMsg = '删除失败'
    if (error.response?.data?.detail) {
      errorMsg = '删除失败: ' + JSON.stringify(error.response.data.detail)
    } else if (error.response?.data?.message) {
      errorMsg = '删除失败: ' + error.response.data.message
    }
    ElMessage.error(errorMsg)
  }
}

function printMinutesToPDF() {
  const printContent = document.getElementById('minutes-print-content')
  if (!printContent) {
    ElMessage.error('无法找到要打印的内容')
    return
  }
  
  const printWindow = window.open('', '_blank')
  if (!printWindow) {
    ElMessage.error('无法打开打印窗口，请检查浏览器弹窗设置')
    return
  }
  
  const sectionsHtml = (currentMinutes.value?.sections || []).map(section => `
    <div class="section">
      <div class="section-title">${section.title}</div>
      <div class="section-content">${renderMarkdown(section.content) || ''}</div>
    </div>
  `).join('')
  
  printWindow.document.write(`
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="UTF-8">
      <title>${currentMinutes.value?.meeting_title || '会议纪要'}</title>
      <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
          font-family: 'Microsoft YaHei', 'PingFang SC', 'SimHei', sans-serif; 
          padding: 20mm; 
          font-size: 12pt;
          line-height: 1.6;
        }
        h1 { font-size: 18pt; margin-bottom: 10pt; }
        .meta { color: #666; font-size: 10pt; margin-bottom: 15pt; }
        .section { margin-bottom: 15pt; page-break-inside: avoid; }
        .section-title { font-size: 14pt; font-weight: bold; margin-bottom: 8pt; color: #333; }
        .section-content { font-size: 11pt; }
        .section-content h1, .section-content h2, .section-content h3 { margin-top: 0.8em; margin-bottom: 0.3em; }
        .section-content p { margin: 0.5em 0; }
        .section-content ul, .section-content ol { margin: 0.5em 0; padding-left: 2em; }
        .section-content code { background: #f5f5f5; padding: 0.1em 0.3em; border-radius: 2px; font-family: 'Courier New', monospace; }
        .section-content pre { background: #f5f5f5; padding: 0.5em; border-radius: 3px; margin: 0.5em 0; }
        .section-content pre code { background: transparent; padding: 0; }
        .section-content blockquote { border-left: 3px solid #409eff; padding-left: 1em; margin: 0.5em 0; color: #666; }
        @media print {
          body { padding: 0; }
        }
      </style>
    </head>
    <body>
      <h1>${currentMinutes.value?.meeting_title || '会议纪要'}</h1>
      <div class="meta">
        ${currentMinutes.value?.meeting_date ? `<p>会议日期：${formatDateTime(currentMinutes.value?.meeting_date)}</p>` : ''}
        ${currentMinutes.value?.llm_model ? `<p>生成模型：${currentMinutes.value.llm_model}</p>` : ''}
      </div>
      ${sectionsHtml}
    </body>
    </html>
  `)
  
  printWindow.document.close()
  printWindow.onload = () => {
    printWindow.print()
  }
}

function printTasksToPDF() {
  if (taskList.value.length === 0) {
    ElMessage.warning('没有任务可打印')
    return
  }
  
  const printWindow = window.open('', '_blank')
  if (!printWindow) {
    ElMessage.error('无法打开打印窗口，请检查浏览器弹窗设置')
    return
  }
  
  const tasksHtml = taskList.value.map((task, index) => {
    const priorityText = { low: '低', medium: '中', high: '高' }
    const statusText = { pending: '待处理', in_progress: '进行中', done: '已完成', cancelled: '已取消' }
    
    const formatList = (arr) => {
      if (!arr) return ''
      if (Array.isArray(arr)) return arr.join(', ')
      return String(arr)
    }
    
    return `
      <div class="task" style="margin-bottom: 15pt; padding-bottom: 15pt; border-bottom: 1px solid #eee;">
        <div class="task-title" style="font-size: 12pt; font-weight: bold; margin-bottom: 5pt;">
          ${index + 1}. ${task.title || '未命名任务'}
        </div>
        <div style="font-size: 10pt; color: #666;">
          ${task.accountable ? `<p>当责人(A)：${task.accountable}</p>` : ''}
          ${task.assignee_name ? `<p>执行人(R)：${task.assignee_name}</p>` : ''}
          ${task.consulted ? `<p>咨询对象(C)：${formatList(task.consulted)}</p>` : ''}
          ${task.informed ? `<p>知会人员(I)：${formatList(task.informed)}</p>` : ''}
          ${task.planned_start ? `<p>计划开始：${task.planned_start}</p>` : ''}
          ${task.due_date ? `<p>截止日期：${task.due_date}</p>` : ''}
          ${task.priority ? `<p>优先级：${priorityText[task.priority] || task.priority}</p>` : ''}
          ${task.status ? `<p>状态：${statusText[task.status] || task.status}</p>` : ''}
          ${task.deliverable ? `<p>交付物：${task.deliverable}</p>` : ''}
          ${task.description ? `<p style="margin-top: 5pt;">描述：${task.description}</p>` : ''}
        </div>
      </div>
    `
  }).join('')
  
  printWindow.document.write(`
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="UTF-8">
      <title>${currentMinutes.value?.meeting_title || '待办任务'}</title>
      <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
          font-family: 'Microsoft YaHei', 'PingFang SC', 'SimHei', sans-serif; 
          padding: 20mm; 
          font-size: 12pt;
          line-height: 1.6;
        }
        h1 { font-size: 18pt; margin-bottom: 10pt; }
        .meta { color: #666; font-size: 10pt; margin-bottom: 15pt; }
        @media print {
          body { padding: 0; }
        }
      </style>
    </head>
    <body>
      <h1>${currentMinutes.value?.meeting_title || '待办任务'}</h1>
      <div class="meta">
        <p>导出时间：${new Date().toLocaleString('zh-CN')}</p>
        <p>共 ${taskList.value.length} 项任务</p>
      </div>
      ${tasksHtml}
    </body>
    </html>
  `)
  
  printWindow.document.close()
  printWindow.onload = () => {
    printWindow.print()
  }
}

async function publishTaskToDangze(task) {
  if (!getDangzeToken()) {
    pendingPublishTask.value = task
    pendingPublishAll.value = false
    showDangzeLoginDialog.value = true
    refreshDangzeCaptcha()
    return
  }
  
  if (task.published_to_dangze) {
    ElMessage.info('该任务已经发布过了')
    return
  }
  
  try {
    const taskData = {
      title: task.title,
      description: task.description || '',
      accountableId: '', 
      responsibleId: '', 
      consultantIds: Array.isArray(task.consulted) ? task.consulted.join(',') : (task.consulted || ''),
      informedIds: Array.isArray(task.informed) ? task.informed.join(',') : (task.informed || ''),
      startTime: task.planned_start ? `${task.planned_start} 00:00:00` : '',
      endTime: task.due_date ? `${task.due_date} 23:59:59` : '',
      deliverableRequirement: task.deliverable || '',
      sourceType: 1, 
      meetingNo: currentMinutes.value?.minutes_id || '',
      progress: task.status === 'done' ? 100 : (task.status === 'in_progress' ? 50 : 0),
      status: mapStatusToDangze(task.status)
    }
    
    const res = await publishDangzeTask(taskData)
    if (res.success) {
      task.published_to_dangze = true
      addPublishedTaskId(task.task_id)
      ElMessage.success(`任务"${task.title}"已成功发布到当责系统`)
    } else {
      ElMessage.error(res.message || '发布失败')
    }
  } catch (error) {
    console.error('发布任务到当责系统失败:', error)
    const errorMsg = error.response?.data?.message || error.message
    if (errorMsg?.includes('Token失效') || errorMsg?.includes('重新登录')) {
      ElMessage.warning('当责系统登录已过期，请重新登录')
      clearDangzeToken()
      pendingPublishTask.value = task
      showDangzeLoginDialog.value = true
      refreshDangzeCaptcha()
    } else {
      ElMessage.error('发布失败: ' + (error.message || '请检查网络连接'))
    }
  }
}

async function publishAllTasksToDangze() {
  if (!getDangzeToken()) {
    pendingPublishTask.value = null
    pendingPublishAll.value = true
    showDangzeLoginDialog.value = true
    refreshDangzeCaptcha()
    return
  }
  
  const unpublishedTasks = taskList.value.filter(task => !task.published_to_dangze)
  
  if (unpublishedTasks.length === 0) {
    ElMessage.info('所有任务都已经发布过了')
    return
  }
  
  isPublishing.value = true
  let successCount = 0
  let failCount = 0
  
  for (const task of unpublishedTasks) {
    try {
      const taskData = {
        title: task.title,
        description: task.description || '',
        accountableId: '',
        responsibleId: '',
        consultantIds: Array.isArray(task.consulted) ? task.consulted.join(',') : (task.consulted || ''),
        informedIds: Array.isArray(task.informed) ? task.informed.join(',') : (task.informed || ''),
        startTime: task.planned_start ? `${task.planned_start} 00:00:00` : '',
        endTime: task.due_date ? `${task.due_date} 23:59:59` : '',
        deliverableRequirement: task.deliverable || '',
        sourceType: 1,
        meetingNo: currentMinutes.value?.minutes_id || '',
        progress: task.status === 'done' ? 100 : (task.status === 'in_progress' ? 50 : 0),
        status: mapStatusToDangze(task.status)
      }
      
      const res = await publishDangzeTask(taskData)
      if (res.success) {
        task.published_to_dangze = true
        addPublishedTaskId(task.task_id)
        successCount++
      } else {
        failCount++
      }
    } catch (error) {
      console.error(`发布任务"${task.title}"失败:`, error)
      const errorMsg = error.response?.data?.message || error.message
      if (errorMsg?.includes('Token失效') || errorMsg?.includes('重新登录')) {
        ElMessage.warning('当责系统登录已过期，请重新登录')
        clearDangzeToken()
        isPublishing.value = false
        showDangzeLoginDialog.value = true
        refreshDangzeCaptcha()
        return
      }
      failCount++
    }
  }
  
  isPublishing.value = false
  
  if (successCount > 0 && failCount === 0) {
    ElMessage.success(`成功发布 ${successCount} 个任务到当责系统`)
  } else if (successCount > 0 && failCount > 0) {
    ElMessage.warning(`发布完成：${successCount} 个成功，${failCount} 个失败`)
  } else {
    ElMessage.error(`发布失败：${failCount} 个任务`)
  }
}

async function publishSelectedTasks() {
  if (selectedTasks.value.length === 0) {
    ElMessage.warning('请先选择要发布的任务')
    return
  }
  
  if (!getDangzeToken()) {
    pendingPublishSelected.value = true
    pendingPublishTask.value = null
    pendingPublishAll.value = false
    showDangzeLoginDialog.value = true
    refreshDangzeCaptcha()
    return
  }
  
  isPublishing.value = true
  let successCount = 0
  let failCount = 0
  
  const tasksToPublish = taskList.value.filter(task => selectedTasks.value.includes(task.task_id))
  
  for (const task of tasksToPublish) {
    if (task.published_to_dangze) {
      continue
    }
    
    try {
      const taskData = {
        title: task.title,
        description: task.description || '',
        accountableId: '',
        responsibleId: '',
        consultantIds: Array.isArray(task.consulted) ? task.consulted.join(',') : (task.consulted || ''),
        informedIds: Array.isArray(task.informed) ? task.informed.join(',') : (task.informed || ''),
        startTime: task.planned_start ? `${task.planned_start} 00:00:00` : '',
        endTime: task.due_date ? `${task.due_date} 23:59:59` : '',
        deliverableRequirement: task.deliverable || '',
        sourceType: 1,
        meetingNo: currentMinutes.value?.minutes_id || '',
        progress: task.status === 'done' ? 100 : (task.status === 'in_progress' ? 50 : 0),
        status: mapStatusToDangze(task.status)
      }
      
      const res = await publishDangzeTask(taskData)
      if (res.success) {
        task.published_to_dangze = true
        addPublishedTaskId(task.task_id)
        successCount++
      } else {
        failCount++
      }
    } catch (error) {
      console.error(`发布任务"${task.title}"失败:`, error)
      const errorMsg = error.response?.data?.message || error.message
      if (errorMsg?.includes('Token失效') || errorMsg?.includes('重新登录')) {
        ElMessage.warning('当责系统登录已过期，请重新登录')
        clearDangzeToken()
        isPublishing.value = false
        selectedTasks.value = []
        isSelectionMode.value = false
        showDangzeLoginDialog.value = true
        refreshDangzeCaptcha()
        return
      }
      failCount++
    }
  }
  
  isPublishing.value = false
  selectedTasks.value = []
  isSelectionMode.value = false
  
  if (successCount > 0 && failCount === 0) {
    ElMessage.success(`成功发布 ${successCount} 个任务到当责系统`)
  } else if (successCount > 0 && failCount > 0) {
    ElMessage.warning(`发布完成：${successCount} 个成功，${failCount} 个失败`)
  } else {
    ElMessage.error(`发布失败：${failCount} 个任务`)
  }
}

function generateDangzeCaptchaKey() {
  return 'xxxx-xxxx-xxxx'.replace(/x/g, () => Math.floor(Math.random() * 16).toString(16))
}

async function refreshDangzeCaptcha() {
  dangzeLoginLoading.value = true
  dangzeLoginError.value = ''
  try {
    dangzeCaptchaKey.value = generateDangzeCaptchaKey()
    const captchaRes = await getCaptcha(dangzeCaptchaKey.value)
    if (captchaRes.result) {
      dangzeCaptchaImage.value = captchaRes.result
    }
  } catch (error) {
    console.error('获取验证码失败:', error)
    dangzeLoginError.value = '获取验证码失败'
  } finally {
    dangzeLoginLoading.value = false
  }
}

async function handleDangzeLogin() {
  if (!dangzeCaptchaCode.value) {
    dangzeLoginError.value = '请输入验证码'
    return
  }

  dangzeLoginLoading.value = true
  dangzeLoginError.value = ''
  try {
    const res = await loginDangze('aimeeting', '123456', dangzeCaptchaCode.value, dangzeCaptchaKey.value)
    if (res.result && res.result.token) {
      setDangzeToken(res.result.token)
      ElMessage.success('登录成功')
      showDangzeLoginDialog.value = false
      dangzeCaptchaCode.value = ''
      if (pendingPublishSelected.value) {
        pendingPublishSelected.value = false
        await publishSelectedTasks()
      } else if (pendingPublishTask.value) {
        const task = pendingPublishTask.value
        pendingPublishTask.value = null
        await publishTaskToDangze(task)
      } else if (pendingPublishAll.value) {
        pendingPublishAll.value = false
        await publishAllTasksToDangze()
      }
    } else {
      dangzeLoginError.value = res.message || '登录失败'
      refreshDangzeCaptcha()
    }
  } catch (error) {
    console.error('登录失败:', error)
    dangzeLoginError.value = error.response?.data?.message || '登录失败，请重试'
    refreshDangzeCaptcha()
  } finally {
    dangzeLoginLoading.value = false
  }
}

function mapStatusToDangze(status) {
  const statusMap = {
    'pending': '0',
    'in_progress': '1',
    'done': '2',
    'cancelled': '2'
  }
  return statusMap[status] || '0'
}
</script>

<style scoped>
.minutes-page {
  padding: 24px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.minutes-detail {
  max-height: 600px;
  overflow-y: auto;
}

.sections-container {
  margin-top: 16px;
}

.minutes-header {
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
  margin-bottom: 16px;
}

.minutes-header h3 {
  margin: 0 0 8px 0;
  color: #303133;
}

.minutes-header p {
  margin: 4px 0;
  color: #606266;
  font-size: 14px;
}

.section-item {
  padding: 16px;
  background: #f9f9f9;
  border-radius: 8px;
  margin-bottom: 12px;
}

.section-item h4 {
  margin: 0 0 8px 0;
  color: #409eff;
  font-size: 16px;
}

.section-content {
  margin: 0;
  line-height: 1.6;
  color: #444;
  font-family: inherit;
  background: transparent;
}

.markdown-body {
  font-size: 14px;
  line-height: 1.8;
  color: #333;
}

.markdown-body h1,
.markdown-body h2,
.markdown-body h3,
.markdown-body h4,
.markdown-body h5,
.markdown-body h6 {
  margin-top: 1em;
  margin-bottom: 0.5em;
  font-weight: 600;
  color: #2c3e50;
}

.markdown-body h1 { font-size: 1.5em; border-bottom: 2px solid #e4e7ed; padding-bottom: 0.3em; }
.markdown-body h2 { font-size: 1.3em; border-bottom: 1px solid #e4e7ed; padding-bottom: 0.2em; }
.markdown-body h3 { font-size: 1.1em; }
.markdown-body h4 { font-size: 1em; }

.markdown-body p {
  margin: 0.8em 0;
}

.markdown-body ul,
.markdown-body ol {
  margin: 0.8em 0;
  padding-left: 2em;
}

.markdown-body li {
  margin: 0.3em 0;
}

.markdown-body code {
  background: #f6f7f8;
  padding: 0.2em 0.4em;
  border-radius: 3px;
  font-family: 'Courier New', monospace;
  font-size: 0.9em;
  color: #e74c3c;
}

.markdown-body pre {
  background: #f6f7f8;
  padding: 1em;
  border-radius: 4px;
  overflow-x: auto;
  margin: 1em 0;
}

.markdown-body pre code {
  background: transparent;
  padding: 0;
  color: #333;
}

.markdown-body blockquote {
  margin: 1em 0;
  padding: 0.5em 1em;
  border-left: 4px solid #409eff;
  background: #f5f7fa;
  color: #606266;
}

.markdown-body table {
  border-collapse: collapse;
  width: 100%;
  margin: 1em 0;
}

.markdown-body th,
.markdown-body td {
  border: 1px solid #dcdfe6;
  padding: 0.5em 1em;
  text-align: left;
}

.markdown-body th {
  background: #f5f7fa;
  font-weight: 600;
}

.markdown-body a {
  color: #409eff;
  text-decoration: none;
}

.markdown-body a:hover {
  text-decoration: underline;
}

.markdown-body hr {
  border: none;
  border-top: 1px solid #e4e7ed;
  margin: 1.5em 0;
}

.full-content {
  padding: 16px;
  background: #f9f9f9;
  border-radius: 8px;
}

.full-content h3 {
  font-size: 16px;
  margin: 16px 0 8px 0;
  color: #409eff;
  padding-bottom: 8px;
  border-bottom: 1px solid #e4e7ed;
}

.full-content h3:first-child {
  margin-top: 0;
}

.full-content pre {
  white-space: pre-wrap;
  word-wrap: break-word;
  line-height: 1.6;
  color: #444;
  font-family: inherit;
  background: transparent;
  margin: 0;
}

.empty-message {
  text-align: center;
  color: #909399;
  padding: 40px;
}

.task-dialog-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
}

.task-dialog-header h4 {
  margin: 0;
  color: #303133;
}

.empty-tasks {
  text-align: center;
  padding: 40px 20px;
  color: #909399;
}

.empty-tasks p {
  margin: 8px 0;
}

.empty-tasks .tip {
  font-size: 13px;
  color: #c0c4cc;
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
