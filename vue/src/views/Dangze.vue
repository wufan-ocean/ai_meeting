<template>
  <div class="dangze-page">
    <div v-if="!isLoggedIn" class="login-container">
      <el-card class="login-card">
        <div class="card-header">
          <h2>当责系统</h2>
          <el-button link type="danger" @click="logout" v-if="hasToken">退出登录</el-button>
        </div>
        <p class="login-hint">请输入验证码完成登录</p>
        
        <div class="captcha-section" v-if="captchaImage">
          <img :src="captchaImage" alt="验证码" class="captcha-image" />
          <el-button @click="refreshCaptcha" :loading="loading">
            刷新
          </el-button>
        </div>
        
        <el-input 
          v-model="captchaCode" 
          placeholder="请输入验证码"
          class="captcha-input"
          @keyup.enter="handleLogin"
          :disabled="!captchaImage"
        />
        
        <el-button type="primary" @click="handleLogin" :loading="loading" class="login-btn">
          登录
        </el-button>
        
        <p v-if="errorMessage" class="error-message">{{ errorMessage }}</p>
      </el-card>
    </div>

    <div v-else class="main-content">
      <div class="page-header">
        <h2>当责系统</h2>
        <div class="header-actions">
          <el-button @click="loadUsers">刷新人员</el-button>
          <el-button @click="loadDepartments">刷新部门</el-button>
          <el-button @click="loadTasks">刷新任务</el-button>
          <el-button type="primary" @click="showCreateDialog">
            创建任务
          </el-button>
        </div>
      </div>

      <div class="filter-bar">
        <el-input v-model="searchKeyword" placeholder="搜索任务名称" />
        <el-select v-model="filterStatus" placeholder="按状态筛选">
          <el-option label="全部" value="" />
          <el-option label="待处理" value="0" />
          <el-option label="进行中" value="1" />
          <el-option label="已完成" value="2" />
        </el-select>
        <el-tree-select 
          v-model="selectedDepartment" 
          :data="departmentOptions" 
          placeholder="按部门筛选"
          clearable
          check-strictly
          :render-after-expand="false"
          style="width: 200px;"
        />
      </div>

      <el-card>
        <h3>任务列表</h3>
        <el-table :data="filteredTasks" border>
          <el-table-column prop="title" label="任务名称" min-width="300" show-overflow-tooltip />
          <el-table-column prop="accountableName" label="当责人(A)" width="120" />
          <el-table-column prop="responsibleName" label="执行人(R)" width="120" />
          <el-table-column label="部门" width="150">
            <template #default="scope">
              {{ getDepartmentName(scope.row.accountOrgCode) }}
            </template>
          </el-table-column>
          <el-table-column prop="startTime" label="计划开始" width="180">
            <template #default="scope">
              {{ formatDateTime(scope.row.startTime) }}
            </template>
          </el-table-column>
          <el-table-column prop="endTime" label="计划结束" width="180">
            <template #default="scope">
              {{ formatDateTime(scope.row.endTime) }}
            </template>
          </el-table-column>
          <el-table-column prop="progress" label="进度" width="100">
            <template #default="scope">
              <el-progress :percentage="scope.row.progress || 0" />
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="scope">
              <el-tag :type="getStatusType(scope.row.status)">
                {{ getStatusText(scope.row.status) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="标签" width="120">
            <template #default="scope">
              <el-tag
                v-for="tag in getTaskTagsForTask(scope.row.id)"
                :key="tag.id"
                size="small"
                style="margin-right: 4px;"
              >
                {{ tag.name }}
              </el-tag>
              <span v-if="!getTaskTagsForTask(scope.row.id).length" style="color: #999;">无</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="200">
            <template #default="scope">
              <el-button size="small" @click="editTask(scope.row)">编辑</el-button>
              <el-button size="small" type="danger" @click="deleteTask(scope.row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>

      <el-dialog v-model="showDialog" :title="isEditing ? '编辑任务' : '创建任务'" width="700px">
        <el-form :model="taskForm" label-width="100px">
          <el-form-item label="任务名称" required>
            <el-input v-model="taskForm.title" placeholder="请输入任务名称" />
          </el-form-item>
          
          <el-form-item label="任务描述">
            <el-input v-model="taskForm.description" type="textarea" rows="3" />
          </el-form-item>
          
          <el-form-item label="当责人(A)" required>
            <el-select 
              v-model="taskForm.accountableId" 
              filterable 
              placeholder="请选择当责人"
              @change="handleUserSelect('accountable', $event)"
            >
              <el-option
                v-for="user in filteredUsers"
                :key="user.id"
                :label="user.realname"
                :value="user.id"
              >
                <span>{{ user.realname }}</span>
                <span class="user-dept">{{ getUserDepartment(user) }}</span>
              </el-option>
            </el-select>
          </el-form-item>
          
          <el-form-item label="执行人(R)">
            <el-select 
              v-model="taskForm.responsibleId" 
              filterable 
              placeholder="请选择执行人"
            >
              <el-option
                v-for="user in filteredUsers"
                :key="user.id"
                :label="user.realname"
                :value="user.id"
              >
                <span>{{ user.realname }}</span>
                <span class="user-dept">{{ getUserDepartment(user) }}</span>
              </el-option>
            </el-select>
          </el-form-item>
          
          <el-form-item label="咨询对象(C)">
            <el-select 
              v-model="taskForm.consultantIds" 
              multiple 
              filterable 
              placeholder="请选择咨询对象"
            >
              <el-option
                v-for="user in filteredUsers"
                :key="user.id"
                :label="user.realname"
                :value="user.id"
              >
                <span>{{ user.realname }}</span>
                <span class="user-dept">{{ getUserDepartment(user) }}</span>
              </el-option>
            </el-select>
          </el-form-item>
          
          <el-form-item label="告知对象(I)">
            <el-select 
              v-model="taskForm.informedIds" 
              multiple 
              filterable 
              placeholder="请选择告知对象"
            >
              <el-option
                v-for="user in filteredUsers"
                :key="user.id"
                :label="user.realname"
                :value="user.id"
              >
                <span>{{ user.realname }}</span>
                <span class="user-dept">{{ getUserDepartment(user) }}</span>
              </el-option>
            </el-select>
          </el-form-item>
          
          <el-form-item label="计划时间">
            <el-date-picker
              v-model="taskTimeRange"
              type="daterange"
              range-separator="至"
              start-placeholder="开始日期"
              end-placeholder="结束日期"
              value-format="YYYY-MM-DD HH:mm:ss"
            />
          </el-form-item>
          
          <el-form-item label="交付物标准">
            <el-input v-model="taskForm.deliverableRequirement" type="textarea" rows="2" />
          </el-form-item>
          
          <el-form-item label="来源">
            <el-radio-group v-model="taskForm.sourceType">
              <el-radio :label="0">手动创建</el-radio>
              <el-radio :label="1">会议导入</el-radio>
            </el-radio-group>
          </el-form-item>
          
          <el-form-item label="会议编号" v-if="taskForm.sourceType === 1">
            <el-input v-model="taskForm.meetingNo" placeholder="请输入会议编号" />
          </el-form-item>
        </el-form>
        
        <template #footer>
          <el-button @click="showDialog = false">取消</el-button>
          <el-button @click="saveDraft" :loading="loading">保存草稿</el-button>
          <el-button type="primary" @click="publishTask" :loading="loading">
            保存并发布
          </el-button>
        </template>
      </el-dialog>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { 
  getCaptcha, 
  loginDangze,
  getDangzeUsers,
  getDangzeDepartments,
  getDangzeToken,
  setDangzeToken,
  clearDangzeToken,
  saveDangzeDraft,
  publishDangzeTask,
  getTaskTags,
  getDangzeTasks
} from '@/services/dangze'
import { ElMessage } from 'element-plus'

const isLoggedIn = ref(false)
const hasToken = ref(false)
const loading = ref(false)
const captchaImage = ref('')
const captchaCode = ref('')
const checkKey = ref('')
const errorMessage = ref('')

const users = ref([])
const tasks = ref([])
const searchKeyword = ref('')
const filterStatus = ref('')
const departments = ref([])
const selectedDepartment = ref('')
const taskTagsMap = ref({})

const showDialog = ref(false)
const isEditing = ref(false)
const currentTaskId = ref(null)

const taskTimeRange = ref([])

const taskForm = ref({
  title: '',
  description: '',
  accountableId: '',
  responsibleId: '',
  consultantIds: [],
  informedIds: [],
  startTime: '',
  endTime: '',
  deliverableRequirement: '',
  sourceType: 0,
  meetingNo: ''
})

const filteredTasks = computed(() => {
  const filtered = tasks.value.filter(task => {
    const matchKeyword = !searchKeyword.value || 
      task.title.toLowerCase().includes(searchKeyword.value.toLowerCase())
    const matchStatus = !filterStatus.value || task.status === filterStatus.value
    const matchDepartment = !selectedDepartment.value || 
      task.accountOrgCode === selectedDepartment.value ||
      task.accountOrgCode?.startsWith(selectedDepartment.value)
    return matchKeyword && matchStatus && matchDepartment
  })
  return filtered
})

const departmentOptions = computed(() => {
  return transformToTree(departments.value)
})

function transformToTree(depts) {
  return depts.map(dept => ({
    value: dept.orgCode || dept.id,
    label: dept.departName,
    children: dept.children ? transformToTree(dept.children) : undefined
  }))
}

const filteredUsers = computed(() => {
  if (!selectedDepartment.value) {
    return users.value
  }
  return users.value.filter(user => user.departIds?.includes(selectedDepartment.value))
})

function getUserDepartment(user) {
  if (!user.departIds || !departments.value.length) return ''
  
  const deptId = user.departIds.split(',')[0]
  const findDepartment = (depts, id) => {
    for (const dept of depts) {
      if (dept.id === id) return dept.departName
      if (dept.children) {
        const found = findDepartment(dept.children, id)
        if (found) return found
      }
    }
    return null
  }
  
  return findDepartment(departments.value, deptId) || ''
}

function generateKey() {
  const chars = 'abcdefghijklmnopqrstuvwxyz0123456789'
  let key = ''
  for (let i = 0; i < 16; i++) {
    key += chars[Math.floor(Math.random() * chars.length)]
  }
  return key
}

onMounted(async () => {
  const token = getDangzeToken()
  hasToken.value = !!token
  if (token) {
    isLoggedIn.value = true
    try {
      await Promise.all([loadDepartments(), loadUsers(), loadTasks()])
    } catch (error) {
      clearDangzeToken()
      hasToken.value = false
      isLoggedIn.value = false
      token = null
    }
  }
  
  if (!token) {
    await refreshCaptcha()
  }
})

async function refreshCaptcha() {
  loading.value = true
  errorMessage.value = ''
  try {
    checkKey.value = generateKey()
    const res = await getCaptcha(checkKey.value)
    console.log('Captcha response:', res)
    if (res && res.success && res.result) {
      let base64 = res.result
      if (base64.startsWith('data:')) {
        captchaImage.value = base64
      } else {
        captchaImage.value = `data:image/jpeg;base64,${base64}`
      }
      isLoggedIn.value = false
    } else {
      errorMessage.value = '获取验证码失败'
    }
  } catch (error) {
    errorMessage.value = '获取验证码失败: ' + (error.message || '网络错误')
    console.error('Captcha error:', error)
  } finally {
    loading.value = false
  }
}

async function handleLogin() {
  if (!captchaCode.value) {
    errorMessage.value = '请输入验证码'
    return
  }
  
  loading.value = true
  errorMessage.value = ''
  try {
    const res = await loginDangze(
      'aimeeting',
      '123456',
      captchaCode.value,
      checkKey.value
    )
    console.log('Login response:', res)
    
    if (res.success) {
      if (res.result && res.result.token) {
        setDangzeToken(res.result.token)
        isLoggedIn.value = true
        hasToken.value = true
        await loadUsers()
        ElMessage.success('登录成功')
      } else {
        errorMessage.value = '登录失败，未获取到token'
      }
    } else {
      errorMessage.value = res.message || '登录失败'
      await refreshCaptcha()
    }
  } catch (error) {
    console.error('Login error:', error)
    errorMessage.value = error.response?.data?.message || '登录失败，请重试'
    await refreshCaptcha()
  } finally {
    loading.value = false
  }
}

function logout() {
  clearDangzeToken()
  hasToken.value = false
  isLoggedIn.value = false
  captchaCode.value = ''
  refreshCaptcha()
}

async function loadUsers() {
  try {
    const res = await getDangzeUsers({ pageSize: 1000 })
    users.value = res.result?.records || []
    console.log('[Users] Loaded users:', users.value.length)
    console.log('[Users] First 5 users:', users.value.slice(0, 5))
    if (users.value.length > 0) {
      console.log('[Users] Sample user fields:', Object.keys(users.value[0]))
    }
    ElMessage.success(`成功加载 ${users.value.length} 名人员`)
  } catch (error) {
    if (error.response?.status === 401 || error.message?.includes('Token')) {
      throw new Error('Token失效')
    }
    ElMessage.error('加载人员列表失败: ' + (error.message || ''))
    console.error(error)
    throw error
  }
}

async function loadDepartments() {
  try {
    const res = await getDangzeDepartments()
    departments.value = res.result || []
    ElMessage.success(`成功加载 ${departments.value.length} 个部门`)
  } catch (error) {
    console.error('加载部门列表失败:', error)
    ElMessage.error('加载部门列表失败')
  }
}

async function loadTasks() {
  try {
    const res = await getDangzeTasks({ pageSize: 100 })
    tasks.value = res.result?.records || []
    tasks.value.forEach(task => {
      task.accountableName = getUserNameById(task.accountableId)
      task.responsibleName = getUserNameById(task.responsibleId)
    })
    ElMessage.success(`成功加载 ${tasks.value.length} 个任务`)
    
    for (const task of tasks.value) {
      try {
        const tagsRes = await getTaskTags(task.id)
        if (tagsRes.success && tagsRes.result) {
          taskTagsMap.value[task.id] = tagsRes.result
        }
      } catch (tagError) {
        console.error(`加载任务${task.id}的标签失败:`, tagError)
      }
    }
  } catch (error) {
    console.error('加载任务列表失败:', error)
    ElMessage.error('加载任务列表失败')
  }
}

function getUserNameById(userId) {
  if (!userId) return ''
  const user = users.value.find(u => u.id === userId)
  if (user) {
    return user.realname || user.username || ''
  }
  console.log(`[User] User not found for ID: ${userId}`)
  return ''
}

function handleUserSelect(type, userId) {
  console.log(`选择了${type}:`, userId)
}

function showCreateDialog() {
  isEditing.value = false
  currentTaskId.value = null
  resetForm()
  showDialog.value = true
}

function editTask(task) {
  isEditing.value = true
  currentTaskId.value = task.id
  taskForm.value = {
    title: task.title,
    description: task.description,
    accountableId: task.accountableId,
    responsibleId: task.responsibleId,
    consultantIds: task.consultantIds?.split(',').filter(Boolean) || [],
    informedIds: task.informedIds?.split(',').filter(Boolean) || [],
    startTime: task.startTime,
    endTime: task.endTime,
    deliverableRequirement: task.deliverableRequirement,
    sourceType: task.sourceType || 0,
    meetingNo: task.meetingNo
  }
  
  if (task.startTime && task.endTime) {
    taskTimeRange.value = [task.startTime, task.endTime]
  }
  
  showDialog.value = true
}

function resetForm() {
  taskForm.value = {
    title: '',
    description: '',
    accountableId: '',
    responsibleId: '',
    consultantIds: [],
    informedIds: [],
    startTime: '',
    endTime: '',
    deliverableRequirement: '',
    sourceType: 0,
    meetingNo: ''
  }
  taskTimeRange.value = []
}

async function saveDraft() {
  if (!validateForm()) return
  
  loading.value = true
  try {
    const data = buildTaskData()
    data.id = currentTaskId.value
    
    await saveDangzeDraft(data)
    ElMessage.success('草稿保存成功')
    showDialog.value = false
    await loadTasks()
  } catch (error) {
    ElMessage.error('保存失败')
    console.error(error)
  } finally {
    loading.value = false
  }
}

async function publishTask() {
  if (!validateForm()) return
  
  loading.value = true
  try {
    const data = buildTaskData()
    data.id = currentTaskId.value
    
    await publishDangzeTask(data)
    ElMessage.success('任务发布成功')
    showDialog.value = false
    await loadTasks()
  } catch (error) {
    ElMessage.error('发布失败')
    console.error(error)
  } finally {
    loading.value = false
  }
}

function buildTaskData() {
  const data = {
    ...taskForm.value,
    consultantIds: taskForm.value.consultantIds.join(','),
    informedIds: taskForm.value.informedIds.join(',')
  }
  
  if (taskTimeRange.value && taskTimeRange.value.length === 2) {
    data.startTime = taskTimeRange.value[0]
    data.endTime = taskTimeRange.value[1]
  }
  
  return data
}

function validateForm() {
  if (!taskForm.value.title) {
    ElMessage.warning('请输入任务名称')
    return false
  }
  if (!taskForm.value.accountableId) {
    ElMessage.warning('请选择当责人')
    return false
  }
  return true
}

async function deleteTask(task) {
  if (!confirm('确定要删除这个任务吗？')) return
  
  try {
    await publishDangzeTask({ id: task.id, delFlag: 1 })
    ElMessage.success('删除成功')
    await loadTasks()
  } catch (error) {
    ElMessage.error('删除失败')
    console.error(error)
  }
}

function getStatusType(status) {
  const types = {
    '0': 'info',
    '1': 'warning',
    '2': 'success'
  }
  return types[status] || 'info'
}

function getStatusText(status) {
  const texts = {
    '0': '待处理',
    '1': '进行中',
    '2': '已完成'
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

function getTaskTagsForTask(taskId) {
  const tags = taskTagsMap.value[taskId]
  if (!tags) return []
  if (Array.isArray(tags)) return tags
  if (tags.records) return tags.records
  return []
}

function getDepartmentName(orgCode) {
  if (!orgCode) return ''
  
  const findDepartment = (depts, code) => {
    for (const dept of depts) {
      console.log(`[Department] Checking dept:`, {
        name: dept.departName || dept.depart_name || dept.name,
        orgCode: dept.orgCode || dept.org_code || dept.code,
        id: dept.id
      })
      
      if (dept.orgCode === code || dept.org_code === code) {
        return dept.departName || dept.depart_name || dept.name || code
      }
      if (dept.children && dept.children.length > 0) {
        const found = findDepartment(dept.children, code)
        if (found) return found
      }
    }
    return null
  }
  
  const result = findDepartment(departments.value, orgCode)
  console.log(`[Department] Looking for orgCode: ${orgCode}, Result:`, result)
  
  return result || orgCode
}
</script>

<style scoped>
.dangze-page {
  padding: 24px;
}

.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 400px;
}

.login-card {
  width: 400px;
  text-align: center;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.card-header h2 {
  margin: 0;
}

.login-card h2 {
  margin-bottom: 8px;
}

.login-hint {
  color: #666;
  margin-bottom: 24px;
}

.captcha-section {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}

.captcha-image {
  border: 1px solid #ddd;
  border-radius: 4px;
}

.captcha-input {
  margin-bottom: 16px;
}

.login-btn {
  width: 100%;
}

.error-message {
  color: #f56c6c;
  margin-top: 12px;
  font-size: 14px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.filter-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
}

.filter-bar .el-input {
  width: 200px;
}

.user-dept {
  color: #999;
  font-size: 12px;
  margin-left: 8px;
}

:deep(.el-select-dropdown__item) {
  height: auto;
  padding: 8px;
}
</style>
