<template>
  <div class="transcriptions-page">
    <div class="page-header">
      <h2>音频转写</h2>
      <el-upload
        class="upload-btn"
        :auto-upload="false"
        :on-change="handleFileChange"
        accept=".wav,.mp3,.m4a,.ogg,.flac"
      >
        <el-button type="primary">
          <component :is="icons.Upload" />
          上传音频
        </el-button>
      </el-upload>
    </div>

    <div class="upload-form" v-if="selectedFile">
      <el-card>
        <h3>上传信息</h3>
        <el-form ref="uploadFormRef" :model="uploadForm" :rules="uploadFormRules">
          <el-form-item label="文件名">
            <el-input :value="selectedFile.name" disabled />
          </el-form-item>
          <el-form-item label="文件大小">
            <el-input :value="formatFileSize(selectedFile.size)" disabled />
            <div v-if="selectedFile.size > 100 * 1024 * 1024" style="color: #e6a23c; font-size: 12px; margin-top: 4px;">
              提示：文件较大，上传可能需要较长时间，请耐心等待
            </div>
          </el-form-item>
          <el-form-item label="会议标题" prop="meeting_title">
            <el-input v-model="uploadForm.meeting_title" placeholder="请输入会议标题" />
          </el-form-item>
          <el-form-item label="会议日期">
            <el-date-picker v-model="uploadForm.meeting_date" type="datetime" placeholder="选择会议日期" />
          </el-form-item>
          <el-form-item label="描述">
            <el-input v-model="uploadForm.description" type="textarea" placeholder="请输入备注说明" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="uploadFile" :loading="uploading">确认上传</el-button>
            <el-button @click="selectedFile = null" :disabled="uploading">取消</el-button>
          </el-form-item>
          <el-progress v-if="uploadProgress > 0" :percentage="uploadProgress" :status="uploadProgress === 100 ? 'success' : ''" />
        </el-form>
      </el-card>
    </div>

    <el-card>
      <div class="list-header">
        <h3>音频文件列表</h3>
        <div class="filter-section">
          <el-date-picker
            v-model="filterDate"
            type="date"
            placeholder="筛选日期"
            style="width: 150px; margin-right: 10px;"
            @change="handleFilterChange"
          />
          <el-button size="small" @click="clearFilter" v-if="filterDate">清除筛选</el-button>
        </div>
      </div>
      <el-table :data="filteredFiles" border row-class-name="transcription-row-class">
        <el-table-column label="文件名" width="300">
          <template #default="scope">
            {{ getFileNameWithoutExtension(scope.row.original_name) }}
          </template>
        </el-table-column>
        <el-table-column prop="meeting_title" label="会议标题" />
        <el-table-column prop="transcription_status" label="转写状态">
          <template #default="scope">
            <div style="display: flex; align-items: center; gap: 8px;">
              <el-tag :type="getStatusType(scope.row.transcription_status)">
                {{ getStatusText(scope.row.transcription_status) }}
              </el-tag>
              <span v-if="isFileSubmitting(scope.row.file_id)" style="color: #e6a23c; font-size: 12px; display: flex; align-items: center; gap: 4px;">
                <span class="loading-spinner"></span>
                提交中
              </span>
              <span v-else-if="isFileProcessing(scope.row.file_id) || scope.row.transcription_status === 'processing' || scope.row.transcription_status === 'pending'" style="color: #409eff; font-size: 12px; display: flex; align-items: center; gap: 4px;">
                <span class="loading-spinner"></span>
                转写中
              </span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="会议日期">
          <template #default="scope">
            {{ formatMeetingDate(scope.row) }}
          </template>
        </el-table-column>
        <el-table-column label="操作">
          <template #default="scope">
            <el-button 
              v-if="scope.row.transcription_status !== 'completed' && scope.row.transcription_status !== 'processing'"
              size="small" 
              @click="startTranscription(scope.row)">开始转写</el-button>
            <el-button 
              v-if="scope.row.transcription_status === 'completed' && !isMinutesGenerated(scope.row.file_id)"
              size="small" 
              type="success"
              @click="showGenerateMinutesDialog(scope.row)">生成会议纪要</el-button>
            <el-button 
              v-if="scope.row.transcription_status === 'completed' && isMinutesGenerated(scope.row.file_id)"
              size="small" 
              type="primary"
              @click="viewMinutesForFile(scope.row)">查看会议纪要</el-button>
            <el-button size="small" @click="viewTranscription(scope.row)">查看转写</el-button>
            <el-button size="small" type="danger" @click="deleteFile(scope.row)">删除</el-button>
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
          background
        />
      </div>
    </el-card>

    <el-dialog v-model="showTranscriptionModal" title="转写详情" width="900px">
      <div v-if="currentTranscription" class="transcription-detail">
        <div class="transcription-header">
          <div class="status-row">
            <span class="status-label">状态：</span>
            <el-tag :type="getStatusType(currentTranscription.status)">
              {{ getStatusText(currentTranscription.status) }}
            </el-tag>
            <el-button 
              size="small" 
              type="primary" 
              @click="openUnknownSpeakersDialog"
              v-if="currentTranscription.status === 'completed'"
              style="margin-left: 16px;">
              输入未知说话人
            </el-button>
          </div>
          <p v-if="currentTranscription.progress">进度：{{ currentTranscription.progress }}%</p>
          <p v-if="currentTranscription.duration_seconds">时长：{{ formatDuration(currentTranscription.duration_seconds) }}</p>
        </div>
        
        <div v-if="currentTranscription.status === 'processing'" class="progress-section">
          <div class="progress-info">
            <span class="progress-text">{{ currentJobInfo?.message || '正在处理...' }}</span>
            <span class="progress-time" v-if="currentJobInfo?.estimated_seconds_remaining">
              预计剩余：{{ formatRemainingTime(currentJobInfo.estimated_seconds_remaining) }}
            </span>
          </div>
          <el-progress 
            :percentage="currentJobInfo?.progress || currentTranscription.progress || 0" 
            :stroke-width="20"
            :status="getProgressStatus(currentJobInfo?.progress || 0)"
          />
        </div>
        
        <el-tabs v-model="transcriptionTab">
          <el-tab-pane label="完整文本" name="full">
            <div class="full-text" v-if="currentTranscription.full_text">
              <pre>{{ currentTranscription.full_text }}</pre>
            </div>
            <div v-else-if="currentTranscription.status === 'processing'" class="processing-message">
              转写进行中，请稍后再查看...
            </div>
            <div v-else class="empty-message">
              暂无转写内容
            </div>
          </el-tab-pane>
          <el-tab-pane label="分段详情" name="segments">
            <div v-if="currentTranscription.segments && currentTranscription.segments.length > 0">
              <div v-for="segment in currentTranscription.segments" :key="segment.segment_id" class="segment-item">
                <div class="segment-header">
                  <span class="speaker">{{ segment.speaker_name || segment.speaker_label }}</span>
                  <span class="time">{{ formatTime(segment.time_start) }} - {{ formatTime(segment.time_end) }}</span>
                </div>
                <p class="segment-text">{{ segment.text }}</p>
              </div>
            </div>
            <div v-else class="empty-message">
              暂无分段详情
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
    </el-dialog>

    <el-dialog v-model="showMinutesDialog" title="生成会议纪要" width="500px">
      <el-form :model="minutesForm" label-width="100px">
        <el-form-item label="选择模型">
          <el-select v-model="minutesForm.llm_provider" placeholder="请选择模型提供商" style="width: 100%">
            <el-option label="DeepSeek" value="deepseek" />
          </el-select>
        </el-form-item>
        <el-form-item label="模型名称">
          <el-select v-model="minutesForm.llm_model" placeholder="请选择模型" style="width: 100%">
            <el-option v-if="minutesForm.llm_provider === 'deepseek'" label="deepseek-v4-flash" value="deepseek-v4-flash" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showMinutesDialog = false">取消</el-button>
        <el-button type="primary" @click="handleGenerateMinutes" :loading="generatingMinutes">生成</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showUnknownSpeakersDialog" title="输入未知说话人名字" width="600px">
      <div v-if="unknownSpeakers.length > 0" style="margin-bottom: 20px;">
        <p style="color: #909399; margin-bottom: 16px;">
          以下是转写中检测到的未知说话人，请为每个说话人输入姓名：
        </p>
        <el-form :model="unknownSpeakerNames" label-width="140px">
          <el-form-item 
            v-for="speaker in unknownSpeakers" 
            :key="speaker.speaker_label"
            :label="speaker.speaker_label">
            <el-input 
              v-model="unknownSpeakerNames[speaker.speaker_label]" 
              :placeholder="'请输入' + speaker.speaker_label + '的姓名'"
              style="width: 100%;" />
          </el-form-item>
        </el-form>
      </div>
      <div v-else style="text-align: center; padding: 40px 0; color: #909399;">
        <p>没有检测到未知说话人</p>
        <p style="font-size: 13px; margin-top: 8px;">所有说话人都已命名</p>
      </div>
      <template #footer>
        <el-button @click="showUnknownSpeakersDialog = false">取消</el-button>
        <el-button 
          type="primary" 
          @click="handleUpdateUnknownSpeakers" 
          :loading="updatingSpeakers"
          :disabled="unknownSpeakers.length === 0">
          确认
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, computed, watch, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { useRouter, useRoute } from 'vue-router'
import { uploadAudioFile, getAudioFiles, getAudioFile, deleteAudioFile } from '@/services/files'
import { createTranscription, getTranscription, deleteTranscription, updateTranscriptionSegment, syncTranscription } from '@/services/transcriptions'
import { generateMinutes, deleteMinutes as deleteMinutesApi } from '@/services/minutes'
import { getJob } from '@/services/jobs'
import { deleteVoiceprint, getVoiceprints as getVoiceprintsApi } from '@/services/voiceprints'
import { useTranscriptionStore } from '@/stores/transcription'
import * as icons from 'lucide-vue-next'

const router = useRouter()
const route = useRoute()
const transcriptionStore = useTranscriptionStore()

const files = ref([])
const filterDate = ref(null)
const selectedFile = ref(null)
const uploadFormRef = ref(null)
const uploadForm = ref({
  meeting_title: '',
  meeting_date: '',
  description: ''
})
const uploading = ref(false)
const uploadProgress = ref(0)

const pagination = ref({
  currentPage: 1,
  pageSize: 10,
  total: 0
})

const filteredFiles = computed(() => {
  if (!filterDate.value) {
    return files.value
  }
  const filterDateStr = new Date(filterDate.value).toDateString()
  return files.value.filter(file => {
    if (file.meeting_date) {
      return new Date(file.meeting_date).toDateString() === filterDateStr
    }
    if (file.created_at) {
      return new Date(file.created_at).toDateString() === filterDateStr
    }
    return false
  })
})

const uploadFormRules = {
  meeting_title: [
    { required: true, message: '请输入会议标题', trigger: 'blur' }
  ]
}
const showTranscriptionModal = ref(false)
const currentTranscription = ref(null)
const transcriptionTab = ref('full')

const showMinutesDialog = ref(false)
const generatingMinutes = ref(false)
const minutesForm = ref({
  llm_provider: 'deepseek',
  llm_model: 'deepseek-v4-flash'
})
const currentFileForMinutes = ref(null)

const showUnknownSpeakersDialog = ref(false)
const unknownSpeakers = ref([])
const unknownSpeakerNames = ref({})
const updatingSpeakers = ref(false)

const pollingTimers = ref({})

const currentJobInfo = ref(null)
const transcriptionPollingTimer = ref(null)

// 每10分钟检查一次 processing 状态的定时器
const syncCheckTimer = ref(null)

const minutesGeneratedSet = ref(new Set(JSON.parse(localStorage.getItem('minutes_generated_files') || '[]')))

function isMinutesGenerated(fileId) {
  return minutesGeneratedSet.value.has(fileId)
}

function markMinutesGenerated(fileId) {
  minutesGeneratedSet.value.add(fileId)
  localStorage.setItem('minutes_generated_files', JSON.stringify([...minutesGeneratedSet.value]))
}

function isFileSubmitting(fileId) {
  return transcriptionStore.isSubmitting(fileId)
}

function isFileProcessing(fileId) {
  return transcriptionStore.isProcessing(fileId)
}

function transcriptionRowClass({ row }) {
  if (
    transcriptionStore.isProcessing(row.file_id) || 
    transcriptionStore.isSubmitting(row.file_id) ||
    row.transcription_status === 'processing' ||
    row.transcription_status === 'pending'
  ) {
    return 'processing-row'
  }
  return ''
}

onMounted(async () => {
  const urlToken = route.query.token
  const fileId = route.query.file_id
  
  console.log('[Transcription] URL token exists:', !!urlToken)
  console.log('[Transcription] URL file_id:', fileId)
  
  // 优先使用URL中的token
  if (urlToken) {
    console.log('[Transcription] Saving URL token to localStorage')
    localStorage.setItem('meeting_token', urlToken)
  }
  
  const savedToken = localStorage.getItem('meeting_token')
  console.log('[Transcription] Saved token length:', savedToken?.length)
  console.log('[Transcription] Saved token prefix:', savedToken?.substring(0, 50))
  
  await loadFiles()
  await restoreInProgressTasks()
  
  if (fileId) {
    await nextTick()
    const targetFile = files.value.find(f => f.file_id === fileId)
    console.log('[Transcription] Target file:', targetFile)
    if (targetFile) {
      if (targetFile.transcription_status === 'completed') {
        ElMessage.info('该文件已经完成转写，正在打开转写详情...')
        await viewTranscription(targetFile)
      } else if (targetFile.transcription_status === 'processing' || targetFile.transcription_status === 'pending') {
        ElMessage.info('该文件正在转写中，请稍候...')
        startPollingFile(fileId)
      }
    } else {
      console.log('[Transcription] File not found with file_id:', fileId)
    }
  }
  
  // 启动每10分钟检查一次的定时器
  startSyncCheckTimer()
})

// 每10分钟检查一次 processing 状态的转写任务
async function checkProcessingTranscriptions() {
  console.log('[SyncCheck] 开始检查 processing 状态的文件')
  
  const processingFiles = files.value.filter(f => f.transcription_status === 'processing' || f.transcription_status === 'pending')
  
  if (processingFiles.length === 0) {
    console.log('[SyncCheck] 没有正在转写的文件')
    return
  }
  
  console.log('[SyncCheck] 正在检查', processingFiles.length, '个文件')
  
  for (const file of processingFiles) {
    try {
      // 先获取文件的 transcription_id
      const fileRes = await getAudioFile(file.file_id)
      const fileData = fileRes.data
      
      if (!fileData.transcription_id) {
        console.log('[SyncCheck] 文件', file.file_id, '没有 transcription_id')
        continue
      }
      
      console.log('[SyncCheck] 同步文件:', file.file_id, 'transcription_id:', fileData.transcription_id)
      
      // 调用同步接口
      const res = await syncTranscription(fileData.transcription_id)
      console.log('[SyncCheck] 同步结果:', res)
      
      const status = res.data?.status
      const xunfeiStatus = res.data?.xunfei_status
      
      console.log('[SyncCheck] 文件', file.file_id, '状态:', status, '讯飞状态:', xunfeiStatus)
      
      // 如果转写完成，刷新文件列表和转写结果
      if (status === 'completed' || xunfeiStatus === 4) {
        console.log('[SyncCheck] 文件', file.file_id, '转写完成，刷新结果')
        
        // 刷新文件列表
        await loadFiles()
        
        // 如果当前正在查看这个文件的转写，刷新转写内容
        if (selectedFile.value?.file_id === file.file_id && currentTranscription.value) {
          const transRes = await getTranscription(fileData.transcription_id)
          currentTranscription.value = transRes.data
          ElMessage.success(`文件 "${file.original_name}" 转写已完成，已刷新转写结果！`)
        } else {
          ElMessage.success(`文件 "${file.original_name}" 转写已完成！`)
        }
      }
    } catch (error) {
      console.error('[SyncCheck] 同步文件', file.file_id, '失败:', error)
    }
  }
}

// 启动每10分钟检查一次的定时器
function startSyncCheckTimer() {
  if (syncCheckTimer.value) {
    console.log('[SyncCheck] 定时器已启动')
    return
  }
  
  console.log('[SyncCheck] 启动每10分钟检查一次的定时器')
  
  // 立即执行一次
  checkProcessingTranscriptions()
  
  // 每10分钟执行一次
  syncCheckTimer.value = setInterval(() => {
    checkProcessingTranscriptions()
  }, 10 * 60 * 1000) // 10分钟
}

watch(() => currentTranscription.value, (newVal) => {
  if (newVal && newVal.segments) {
    console.log('currentTranscription 更新了, segments:', newVal.segments)
    newVal.segments.forEach((segment, index) => {
      console.log(`Segment ${index}: speaker_name=${segment.speaker_name}, speaker_label=${segment.speaker_label}`)
    })
  }
}, { deep: true })

async function restoreInProgressTasks() {
  const inProgressFileIds = transcriptionStore.getInProgressFileIds()
  
  for (const fileId of inProgressFileIds) {
    const file = files.value.find(f => f.file_id === fileId)
    if (!file) {
      transcriptionStore.finishTranscription(fileId)
      continue
    }
    
    if (file.transcription_status === 'completed' || file.transcription_status === 'failed') {
      transcriptionStore.finishTranscription(fileId)
      continue
    }
    
    if (file.transcription_status === 'processing' || file.transcription_status === 'pending') {
      startPollingFile(fileId)
    }
  }
}

watch(showTranscriptionModal, (newVal) => {
  if (!newVal) {
    stopTranscriptionPolling()
    currentJobInfo.value = null
  }
})

async function loadFiles() {
  try {
    const params = {
      page: pagination.value.currentPage,
      page_size: pagination.value.pageSize
    }
    console.log('[loadFiles] Loading files with params:', params)
    if (filterDate.value) {
      const date = new Date(filterDate.value)
      params.start_date = date.toISOString().split('T')[0]
      params.end_date = date.toISOString().split('T')[0]
    }
    const res = await getAudioFiles(params)
    console.log('[loadFiles] Response code:', res.code)
    console.log('[loadFiles] Response message:', res.message)
    console.log('[loadFiles] Response:', res)
    
    if (res.code === 401 || res.code === 403) {
      console.error('[Token Error] Token失效，尝试跳转到登录页面')
      ElMessage.error('Token已失效，请重新登录')
      localStorage.removeItem('meeting_token')
      localStorage.removeItem('meeting_user')
      setTimeout(() => {
        window.location.href = '/login'
      }, 1500)
      return
    }
    
    const allFiles = res.data?.items || []
    console.log('[loadFiles] Files count:', allFiles.length)
    files.value = allFiles.filter(audio => !audio.meeting_title?.startsWith('声纹注册_'))
    pagination.value.total = res.data?.total || 0
    console.log('[loadFiles] Updated pagination:', pagination.value)
  } catch (error) {
    console.error('Failed to load files:', error)
    if (error.response?.status === 401 || error.response?.status === 403) {
      console.error('[Token Error] Token失效，尝试跳转到登录页面')
      ElMessage.error('Token已失效，请重新登录')
      localStorage.removeItem('meeting_token')
      localStorage.removeItem('meeting_user')
      setTimeout(() => {
        window.location.href = '/login'
      }, 1500)
    }
  }
}

function handlePageChange(page) {
  console.log('[handlePageChange] Changing to page:', page)
  pagination.value.currentPage = page
  loadFiles()
}

function handleSizeChange(size) {
  console.log('[handleSizeChange] Changing page size to:', size)
  pagination.value.pageSize = size
  pagination.value.currentPage = 1
  loadFiles()
}

function handleFilterChange() {
  pagination.value.currentPage = 1
  loadFiles()
}

function clearFilter() {
  filterDate.value = null
  pagination.value.currentPage = 1
  loadFiles()
}

function handleFileChange(file) {
  selectedFile.value = file.raw
  uploadForm.value.meeting_title = file.name.replace(/\.[^/.]+$/, '')
}

async function uploadFile() {
  if (!selectedFile.value) {
    alert('请先选择文件')
    return
  }

  if (!uploadFormRef.value) return

  try {
    await uploadFormRef.value.validate()
  } catch (error) {
    return
  }

  console.log('Uploading file:', selectedFile.value.name, 'size:', selectedFile.value.size)

  const formData = new FormData()
  formData.append('file', selectedFile.value)
  formData.append('meeting_title', uploadForm.value.meeting_title)
  if (uploadForm.value.meeting_date) {
    const dateValue = uploadForm.value.meeting_date instanceof Date 
      ? uploadForm.value.meeting_date.toISOString() 
      : uploadForm.value.meeting_date
    formData.append('meeting_date', dateValue)
  }
  if (uploadForm.value.description) {
    formData.append('description', uploadForm.value.description)
  }

  uploading.value = true
  uploadProgress.value = 0

  try {
    console.log('Sending upload request...')
    const res = await uploadAudioFile(formData, (progressEvent) => {
      if (progressEvent.total) {
        const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total)
        uploadProgress.value = percent
        console.log('Upload progress:', percent + '%')
      }
    })
    console.log('Upload successful:', res)
    uploadProgress.value = 100
    selectedFile.value = null
    uploadForm.value = {
      meeting_title: '',
      meeting_date: '',
      description: ''
    }
    loadFiles()
    alert('文件上传成功')
  } catch (error) {
    console.error('Failed to upload file:', error)
    console.error('Error response:', error.response)
    console.error('Error message:', error.message)
    
    let errorDetail = '未知错误'
    if (error.response?.data) {
      const data = error.response.data
      console.error('Error data:', JSON.stringify(data, null, 2))
      if (data.detail) {
        errorDetail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)
      } else if (data.message) {
        errorDetail = data.message
      }
    }
    
    console.error('Detailed error:', errorDetail)
    alert('上传失败: ' + errorDetail)
  } finally {
    uploading.value = false
    uploadProgress.value = 0
  }
}

async function startTranscription(row, skipConfirm = false) {
  if (!skipConfirm) {
    const fileName = row.original_name.replace(/\.[^/.]+$/, '')
    const confirmed = confirm(`确定要开始转写 "${fileName}" 吗？\n\n点击"确定"开始转写，点击"取消"放弃。`)
    
    if (!confirmed) {
      return
    }
  }
  
  console.log('[Transcription] 开始转写，file_id:', row.file_id)
  transcriptionStore.startSubmitting(row.file_id)
  
  try {
    console.log('[Transcription] 准备调用API...')
    const res = await createTranscription({
      file_id: row.file_id,
      enable_speaker_diarization: true
    })
    console.log('[Transcription] API调用成功，响应:', res)
    
    transcriptionStore.finishSubmitting(row.file_id)
    
    if (res.data?.job_id) {
      transcriptionStore.startTranscription(row.file_id, res.data.job_id)
    }
    
    await loadFiles()
    startPollingFile(row.file_id)
  } catch (error) {
    console.error('[Transcription] API调用失败:', error)
    console.error('[Transcription] 错误状态:', error.response?.status)
    console.error('[Transcription] 错误数据:', error.response?.data)
    console.error('[Transcription] 错误消息:', error.message)
    transcriptionStore.finishSubmitting(row.file_id)
    alert('创建转写任务失败')
  }
}

function startPollingFile(fileId) {
  if (pollingTimers.value[fileId]) {
    console.log('[Polling] Already polling for fileId:', fileId)
    return
  }
  
  console.log('[Polling] Starting polling for fileId:', fileId)
  transcriptionStore.startTranscription(fileId, null)
  
  pollingTimers.value[fileId] = setInterval(async () => {
    try {
      const res = await getAudioFile(fileId)
      console.log('[Polling] Full response:', res)
      const status = res.data?.transcription_status
      
      console.log('[Polling] FileId:', fileId, 'Status:', status)
      
      const fileIndex = files.value.findIndex(f => f.file_id === fileId)
      console.log('[Polling] File index:', fileIndex)
      if (fileIndex !== -1) {
        console.log('[Polling] Updating status from', files.value[fileIndex].transcription_status, 'to', status)
        files.value[fileIndex].transcription_status = status
        console.log('[Polling] Updated status:', files.value[fileIndex].transcription_status)
      } else {
        console.log('[Polling] File not found in files list!')
      }
      
      if (status === 'completed' || status === 'failed') {
        console.log('[Polling] Transcription completed/failed, stopping...')
        transcriptionStore.finishTranscription(fileId)
        stopPollingFile(fileId)
        if (status === 'completed') {
          ElMessage.success('转写已完成！')
        } else {
          ElMessage.error('转写失败，请重试')
        }
      }
    } catch (error) {
      console.error('Polling error:', error)
    }
  }, 10000)
}

function stopPollingFile(fileId) {
  if (pollingTimers.value[fileId]) {
    clearInterval(pollingTimers.value[fileId])
    delete pollingTimers.value[fileId]
  }
}

async function viewTranscription(row) {
  try {
    const fileRes = await getAudioFile(row.file_id)
    console.log('File details for view:', fileRes)
    
    if (!fileRes.data.transcription_id) {
      alert('该文件尚未完成转写')
      return
    }
    
    const res = await getTranscription(fileRes.data.transcription_id)
    console.log('Transcription details:', res.data)
    console.log('Status:', res.data.status)
    console.log('Segments count:', res.data.segments?.length || 0)
    console.log('Full text preview:', res.data.full_text?.substring(0, 200))
    
    if (res.data.segments && res.data.segments.length > 0) {
      const sortedSegments = [...res.data.segments].sort((a, b) => a.time_start - b.time_start)
      const fullTextLines = sortedSegments.map(segment => {
        const speakerName = segment.speaker_name || segment.speaker_label || '未知说话人'
        return `${speakerName}：${segment.text}`
      })
      res.data.full_text = fullTextLines.join('\n')
      console.log('用segments重新生成了full_text')
    }
    
    currentTranscription.value = res.data
    showTranscriptionModal.value = true
    
    if (res.data.status === 'processing' && res.data.job_id) {
      startTranscriptionPolling(res.data.job_id)
    }
  } catch (error) {
    console.error('Failed to load transcription:', error)
    alert('加载转写详情失败')
  }
}

async function startTranscriptionPolling(jobId) {
  if (transcriptionPollingTimer.value) {
    clearInterval(transcriptionPollingTimer.value)
  }
  
  transcriptionPollingTimer.value = setInterval(async () => {
    try {
      const res = await getJob(jobId)
      currentJobInfo.value = res.data
      
      if (res.data.status === 'completed') {
        clearInterval(transcriptionPollingTimer.value)
        transcriptionPollingTimer.value = null
        
        if (currentTranscription.value) {
          currentTranscription.value.status = 'completed'
          currentTranscription.value.progress = 100
        }
        
        await loadFiles()
      } else if (res.data.status === 'failed') {
        clearInterval(transcriptionPollingTimer.value)
        transcriptionPollingTimer.value = null
        
        if (currentTranscription.value) {
          currentTranscription.value.status = 'failed'
        }
      }
    } catch (error) {
      console.error('Polling job status error:', error)
    }
  }, 3000)
}

function stopTranscriptionPolling() {
  if (transcriptionPollingTimer.value) {
    clearInterval(transcriptionPollingTimer.value)
    transcriptionPollingTimer.value = null
  }
}

async function showGenerateMinutesDialog(row) {
  try {
    const res = await getAudioFile(row.file_id)
    console.log('File details:', res)
    currentFileForMinutes.value = res.data
    minutesForm.value = {
      llm_provider: 'deepseek',
      llm_model: 'deepseek-v4-flash'
    }
    showMinutesDialog.value = true
  } catch (error) {
    console.error('Failed to get file details:', error)
    alert('获取文件详情失败')
  }
}

async function handleGenerateMinutes() {
  if (!currentFileForMinutes.value) return

  console.log('Generating minutes with data:', {
    transcription_id: currentFileForMinutes.value.transcription_id,
    llm_provider: minutesForm.value.llm_provider,
    llm_model: minutesForm.value.llm_model
  })

  generatingMinutes.value = true
  try {
    const res = await generateMinutes({
      transcription_id: currentFileForMinutes.value.transcription_id,
      llm_provider: minutesForm.value.llm_provider,
      llm_model: minutesForm.value.llm_model
    })
    console.log('Minutes generated successfully:', res)
    showMinutesDialog.value = false
    markMinutesGenerated(currentFileForMinutes.value.file_id)
    ElMessage.success('会议纪要生成成功')
  } catch (error) {
    console.error('Failed to generate minutes:', error)
    console.error('Error response:', error.response)
    
    let errorMsg = '生成会议纪要失败'
    if (error.response?.data?.detail) {
      errorMsg = '错误: ' + JSON.stringify(error.response.data.detail)
    } else if (error.response?.data?.message) {
      errorMsg = '错误: ' + error.response.data.message
    }
    
    ElMessage.error(errorMsg)
  } finally {
    generatingMinutes.value = false
  }
}

function viewMinutesForFile(row) {
  router.push({ name: 'Minutes' })
}

function openUnknownSpeakersDialog() {
  if (!currentTranscription.value || !currentTranscription.value.segments) {
    ElMessage.warning('暂无转写片段数据')
    return
  }
  
  const segments = currentTranscription.value.segments
  console.log('打开未知说话人弹窗，segments:', segments)
  
  const speakerMap = new Map()
  
  segments.forEach(segment => {
    if (segment.speaker_label && !speakerMap.has(segment.speaker_label)) {
      const isUnknown = !segment.speaker_name || 
                       segment.speaker_name.includes('未知说话人') ||
                       segment.speaker_name.includes('speaker_')
      
      console.log(`说话人 ${segment.speaker_label}: ${segment.speaker_name} (isUnknown: ${isUnknown})`)
      
      speakerMap.set(segment.speaker_label, {
        speaker_label: segment.speaker_label,
        speaker_name: segment.speaker_name || '',
        isUnknown: isUnknown
      })
    }
  })
  
  const speakers = Array.from(speakerMap.values()).filter(s => s.isUnknown)
  console.log('识别到的未知说话人:', speakers)
  
  speakers.sort((a, b) => {
    const numA = parseInt(a.speaker_label.replace('speaker_', '')) || 0
    const numB = parseInt(b.speaker_label.replace('speaker_', '')) || 0
    return numA - numB
  })
  
  unknownSpeakers.value = speakers
  unknownSpeakerNames.value = {}
  speakers.forEach(speaker => {
    unknownSpeakerNames.value[speaker.speaker_label] = ''
  })
  console.log('unknownSpeakerNames 初始化:', unknownSpeakerNames.value)
  
  showUnknownSpeakersDialog.value = true
}

async function handleUpdateUnknownSpeakers() {
  const hasInput = Object.values(unknownSpeakerNames.value).some(name => name.trim())
  if (!hasInput) {
    ElMessage.warning('请至少输入一个说话人姓名')
    return
  }
  
  updatingSpeakers.value = true
  let successCount = 0
  let failCount = 0
  
  try {
    console.log('开始更新说话人姓名...')
    console.log('unknownSpeakers:', unknownSpeakers.value)
    console.log('unknownSpeakerNames:', unknownSpeakerNames.value)
    console.log('currentTranscription.value.file_id:', currentTranscription.value?.file_id)
    
    await viewTranscription(currentTranscription.value)
    
    console.log('currentTranscription.value.segments:', currentTranscription.value.segments)
    console.log('unknownSpeakers after viewTranscription:', unknownSpeakers.value)
    
    for (const speaker of unknownSpeakers.value) {
      const name = unknownSpeakerNames.value[speaker.speaker_label]?.trim()
      console.log(`处理说话人: ${speaker.speaker_label} -> ${name}`)
      if (!name) continue
      
      const segments = currentTranscription.value.segments.filter(
        s => s.speaker_label === speaker.speaker_label
      )
      console.log(`找到 ${segments.length} 个片段需要更新`)
      
      for (const segment of segments) {
        try {
          const updateRes = await updateTranscriptionSegment(
            currentTranscription.value.transcription_id,
            segment.segment_id,
            { speaker_name: name }
          )
          console.log(`更新片段 ${segment.segment_id} 成功:`, updateRes)
          console.log(`API 返回数据:`, updateRes.data)
          
          if (updateRes.data && updateRes.data.speaker_name) {
            console.log(`后端返回的 speaker_name: ${updateRes.data.speaker_name}`)
          }
          
          segment.speaker_name = name
          console.log(`本地 segment.speaker_name 已设置为: ${name}`)
          successCount++
        } catch (error) {
          console.error(`更新片段 ${segment.segment_id} 失败:`, error)
          console.error('错误详情:', error.response?.data)
          failCount++
        }
      }
    }
    
    console.log(`更新完成: 成功 ${successCount}, 失败 ${failCount}`)
    
    if (failCount === 0) {
      ElMessage.success(`成功更新 ${successCount} 个片段的说话人姓名`)
      showUnknownSpeakersDialog.value = false
      
      if (currentTranscription.value.segments && currentTranscription.value.segments.length > 0) {
        const sortedSegments = [...currentTranscription.value.segments].sort((a, b) => a.time_start - b.time_start)
        const fullTextLines = sortedSegments.map(segment => {
          const speakerName = segment.speaker_name || segment.speaker_label || '未知说话人'
          return `${speakerName}：${segment.text}`
        })
        currentTranscription.value.full_text = fullTextLines.join('\n')
        
        const tempSegments = [...currentTranscription.value.segments]
        currentTranscription.value.segments = []
        currentTranscription.value.segments = tempSegments
        
        console.log('手动生成的 full_text:', currentTranscription.value.full_text)
        console.log('segments 数据:', currentTranscription.value.segments)
      }
      
      ElMessage.warning('提示：说话人姓名已更新，但会议纪要和待办任务需要重新生成才能生效。请在"查看转写"详情中重新点击"生成会议纪要"。')
    } else {
      ElMessage.warning(`更新完成：${successCount} 个成功，${failCount} 个失败`)
    }
  } catch (error) {
    console.error('更新说话人姓名失败:', error)
    ElMessage.error('更新失败：' + (error.message || '未知错误'))
  } finally {
    updatingSpeakers.value = false
  }
}

function formatDuration(seconds) {
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const secs = Math.floor(seconds % 60)
  if (hours > 0) {
    return `${hours}小时${minutes}分${secs}秒`
  }
  return `${minutes}分${secs}秒`
}

function formatRemainingTime(seconds) {
  if (!seconds || seconds <= 0) {
    return '计算中...'
  }
  if (seconds < 60) {
    return `${seconds}秒`
  }
  const minutes = Math.floor(seconds / 60)
  if (minutes < 60) {
    return `${minutes}分`
  }
  const hours = Math.floor(minutes / 60)
  const remainMinutes = minutes % 60
  return `${hours}小时${remainMinutes}分`
}

function getProgressStatus(progress) {
  if (progress >= 100) return 'success'
  if (progress >= 70) return ''
  if (progress >= 30) return 'warning'
  return 'warning'
}

function formatTime(seconds) {
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins}:${secs.toString().padStart(2, '0')}`
}

function formatFileSize(bytes) {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

function getFileNameWithoutExtension(fileName) {
  if (!fileName) return ''
  return fileName.replace(/\.[^/.]+$/, '')
}

function formatMeetingDate(row) {
  if (row.meeting_date) {
    try {
      const date = new Date(row.meeting_date)
      const year = date.getFullYear()
      const month = String(date.getMonth() + 1).padStart(2, '0')
      const day = String(date.getDate()).padStart(2, '0')
      const hours = String(date.getHours()).padStart(2, '0')
      const minutes = String(date.getMinutes()).padStart(2, '0')
      const seconds = String(date.getSeconds()).padStart(2, '0')
      return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`
    } catch (error) {
      console.error('会议日期格式化失败:', error)
      return row.meeting_date
    }
  }
  if (row.created_at) {
    try {
      const date = new Date(row.created_at)
      const year = date.getFullYear()
      const month = String(date.getMonth() + 1).padStart(2, '0')
      const day = String(date.getDate()).padStart(2, '0')
      const hours = String(date.getHours()).padStart(2, '0')
      const minutes = String(date.getMinutes()).padStart(2, '0')
      const seconds = String(date.getSeconds()).padStart(2, '0')
      return `${year}-${month}-${day} ${hours}:${minutes}:${seconds} (默认)`
    } catch (error) {
      console.error('创建时间格式化失败:', error)
      return row.created_at + ' (默认)'
    }
  }
  return '-'
}

function formatDate(dateString) {
  if (!dateString) return ''
  try {
    const date = new Date(dateString)
    const year = date.getFullYear()
    const month = String(date.getMonth() + 1).padStart(2, '0')
    const day = String(date.getDate()).padStart(2, '0')
    return `${year}-${month}-${day}`
  } catch (error) {
    return dateString
  }
}

async function deleteFile(row) {
  if (!confirm('确定要删除这个文件吗？')) return
  
  try {
    const fileRes = await getAudioFile(row.file_id)
    const fileData = fileRes.data
    
    if (fileData.transcription_id) {
      console.log('Deleting transcription:', fileData.transcription_id)
      try {
        await deleteTranscription(fileData.transcription_id)
      } catch (transErr) {
        console.warn('转写记录删除失败（可能已被删除）:', transErr)
      }
    }
    
    await deleteAudioFile(row.file_id)
    loadFiles()
    ElMessage.success('删除成功')
  } catch (error) {
    console.error('Failed to delete file:', error)
    let errorMsg = '删除失败'
    
    if (error.response) {
      const status = error.response.status
      const data = error.response.data
      
      if (status === 500) {
        errorMsg = '服务器内部错误，可能是转写任务或会议纪要未完全清理。请联系管理员或稍后重试。'
        
        if (data?.detail) {
          if (typeof data.detail === 'string') {
            errorMsg = '删除失败: ' + data.detail
          } else {
            errorMsg = '删除失败: 服务器处理错误 - ' + JSON.stringify(data.detail)
          }
        }
      } else if (status === 404) {
        errorMsg = '文件或转写记录不存在，可能已被删除。'
      } else if (status === 400) {
        errorMsg = '删除请求无效: ' + (data?.detail || data?.message || '未知错误')
      } else {
        errorMsg = '删除失败 (' + status + '): ' + (data?.detail || data?.message || '未知错误')
      }
    } else if (error.message) {
      errorMsg = '网络错误: ' + error.message
    }
    
    ElMessage.error(errorMsg)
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
  if (!status) {
    return '待处理'
  }
  const texts = {
    completed: '已完成',
    processing: '处理中',
    pending: '待处理',
    failed: '失败'
  }
  return texts[status] || status
}

// 清理定时器
onUnmounted(() => {
  if (syncCheckTimer.value) {
    clearInterval(syncCheckTimer.value)
    syncCheckTimer.value = null
    console.log('[SyncCheck] 定时器已清理')
  }
  
  // 清理其他定时器
  Object.values(pollingTimers.value).forEach(timer => clearInterval(timer))
  pollingTimers.value = {}
  
  if (transcriptionPollingTimer.value) {
    clearInterval(transcriptionPollingTimer.value)
    transcriptionPollingTimer.value = null
  }
})
</script>

<style scoped>
.transcriptions-page {
  padding: 24px;
}

:deep(.processing-row) {
  animation: processing-pulse 2s ease-in-out infinite;
}

@keyframes processing-pulse {
  0%, 100% {
    background-color: rgba(64, 158, 255, 0.1);
  }
  50% {
    background-color: rgba(64, 158, 255, 0.25);
  }
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.upload-form {
  margin-bottom: 24px;
}

.list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.list-header h3 {
  margin: 0;
}

.filter-section {
  display: flex;
  align-items: center;
}

.transcription-detail {
  max-height: 600px;
  overflow-y: auto;
}

.transcription-header {
  padding: 12px 16px;
  background: #f5f7fa;
  border-radius: 8px;
  margin-bottom: 16px;
}

.transcription-header p {
  margin: 4px 0;
  color: #606266;
  font-size: 14px;
}

.status-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.status-label {
  color: #606266;
  font-size: 14px;
}

.progress-section {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 20px;
  color: white;
}

.progress-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.progress-text {
  font-size: 14px;
  font-weight: 500;
}

.progress-time {
  font-size: 13px;
  opacity: 0.9;
}

.progress-section :deep(.el-progress-bar__outer) {
  background: rgba(255, 255, 255, 0.2);
}

.progress-section :deep(.el-progress__text) {
  color: white !important;
  font-weight: bold;
}

.full-text pre {
  white-space: pre-wrap;
  word-wrap: break-word;
  line-height: 1.8;
  background: #f9f9f9;
  padding: 16px;
  border-radius: 8px;
  font-family: inherit;
  margin: 0;
}

.segment-item {
  padding: 12px 16px;
  background: #f9f9f9;
  border-radius: 8px;
  margin-bottom: 12px;
}

.segment-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.speaker {
  font-weight: bold;
  color: #409eff;
}

.time {
  color: #909399;
  font-size: 12px;
}

.segment-text {
  margin: 0;
  line-height: 1.6;
  color: #444;
}

.empty-message,
.processing-message {
  text-align: center;
  color: #909399;
  padding: 40px;
}

.loading-spinner {
  display: inline-block;
  width: 12px;
  height: 12px;
  border: 2px solid #409eff;
  border-top-color: transparent;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
