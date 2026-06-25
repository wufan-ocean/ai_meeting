<template>
  <div class="debug-container">
    <h2>认证调试页面</h2>
    
    <el-card>
      <h3>1. 当前Token状态</h3>
      <p><strong>localStorage.meeting_token:</strong> {{ tokenFromStorage }}</p>
      <p><strong>是否有token:</strong> {{ tokenFromStorage ? '是' : '否' }}</p>
    </el-card>

    <el-card>
      <h3>2. 测试手动添加Authorization</h3>
      <el-button type="primary" @click="testWithAuth">测试带Authorization的请求</el-button>
      <div v-if="testResult" class="result">
        <pre>{{ JSON.stringify(testResult, null, 2) }}</pre>
      </div>
    </el-card>

    <el-card>
      <h3>3. 查看请求详情（打开控制台）</h3>
      <el-button type="info" @click="logRequestDetails">打印请求详情到控制台</el-button>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import axios from 'axios'

const tokenFromStorage = ref(localStorage.getItem('meeting_token') || '空')
const testResult = ref(null)

async function testWithAuth() {
  const token = localStorage.getItem('meeting_token')
  if (!token) {
    testResult.value = { error: 'localStorage中没有meeting_token' }
    return
  }

  try {
    const response = await axios.get(`${import.meta.env.VITE_API_BASE_URL}/api/v1/minutes`, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })
    testResult.value = { success: true, data: response.data }
  } catch (error) {
    testResult.value = {
      success: false,
      status: error.response?.status,
      data: error.response?.data,
      message: error.message
    }
  }
}

function logRequestDetails() {
  const token = localStorage.getItem('meeting_token')
  console.log('=== 认证信息 ===')
  console.log('localStorage.meeting_token:', token ? '存在 (' + token.length + '字符)' : '不存在')
  console.log('请求头应该是:', token ? `Bearer ${token.substring(0, 30)}...` : '无')
}
</script>

<style scoped>
.debug-container {
  padding: 24px;
}

.result {
  margin-top: 16px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 4px;
}

.result pre {
  margin: 0;
  font-size: 12px;
  white-space: pre-wrap;
}
</style>
