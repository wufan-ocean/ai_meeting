<template>
  <div class="login-container">
    <div class="login-card">
      <div class="login-header">
        <h1>会议助手</h1>
        <p>登录您的账户</p>
      </div>
      <el-form :model="form" ref="formRef" class="login-form">
        <el-form-item label="用户名" prop="username">
          <el-input
            v-model="form.username"
            placeholder="请输入用户名"
            prefix-icon="User"
            size="large"
          />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="请输入密码"
            prefix-icon="Lock"
            size="large"
          />
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            size="large"
            class="login-btn"
            :loading="loading"
            @click="handleLogin"
          >
            登录
          </el-button>
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const form = ref({
  username: '',
  password: ''
})

const formRef = ref(null)
const loading = ref(false)

onMounted(() => {
  if (authStore.isLoggedIn) {
    router.push('/')
  }
})

async function handleLogin() {
  loading.value = true
  const success = await authStore.login(form.value.username, form.value.password)
  loading.value = false
  
  if (success) {
    router.push('/')
  } else {
    alert('登录失败，请检查用户名和密码')
  }
}
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #5c9ded 0%, #3a7bd5 100%);
}

.login-card {
  width: 400px;
  background: white;
  border-radius: 16px;
  padding: 40px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}

.login-header {
  text-align: center;
  margin-bottom: 32px;
}

.login-header h1 {
  font-size: 28px;
  font-weight: 700;
  color: #2c3e50;
  margin: 0 0 8px 0;
}

.login-header p {
  color: #888;
  margin: 0;
}

.login-form {
  width: 100%;
}

.login-form :deep(.el-form-item__label) {
  width: 60px;
}

.login-btn {
  width: 100%;
  background: linear-gradient(135deg, #5c9ded 0%, #3a7bd5 100%);
  border: none;
  height: 44px;
  font-size: 16px;
}

.login-btn:hover {
  opacity: 0.9;
}
</style>
