<template>
  <div class="profile-page">
    <el-card class="profile-card">
      <div class="profile-header">
        <div class="avatar">
          <component :is="icons.User" />
        </div>
        <div class="user-info">
          <h3>{{ user?.display_name || '用户' }}</h3>
          <p>{{ user?.username }}</p>
        </div>
      </div>

      <el-form :model="form" ref="formRef">
        <el-form-item label="显示名称">
          <el-input v-model="form.display_name" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="form.email" placeholder="请输入邮箱地址" />
        </el-form-item>
        <el-form-item label="角色">
          <el-input :value="user?.role === 'admin' ? '管理员' : '普通用户'" disabled />
        </el-form-item>
        <el-form-item label="创建时间">
          <el-input :value="formatDate(user?.created_at)" disabled />
        </el-form-item>
        <el-form-item label="新密码">
          <el-input v-model="form.password" type="password" placeholder="不修改请留空" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="updateProfile">保存修改</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { updateUser } from '@/services/auth'
import * as icons from 'lucide-vue-next'

const authStore = useAuthStore()
const formRef = ref(null)

const user = ref(null)
const form = ref({
  display_name: '',
  email: '',
  password: ''
})

onMounted(() => {
  authStore.loadUserFromStorage()
  user.value = authStore.user
  if (user.value) {
    form.value = {
      display_name: user.value.display_name || '',
      email: user.value.email || '',
      password: ''
    }
  }
})

async function updateProfile() {
  if (!user.value) return

  const data = {
    display_name: form.value.display_name,
    email: form.value.email || undefined
  }

  if (form.value.password) {
    data.password = form.value.password
  }

  try {
    await updateUser(user.value.id, data)
    alert('资料更新成功')
    if (data.password) {
      form.value.password = ''
    }
  } catch (error) {
    console.error('Failed to update profile:', error)
    alert('更新失败')
  }
}

function formatDate(dateStr) {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}
</script>

<style scoped>
.profile-page {
  padding: 24px;
}

.profile-card {
  max-width: 600px;
  margin: 0 auto;
}

.profile-header {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 24px;
  border-bottom: 1px solid #eee;
  margin-bottom: 24px;
}

.avatar {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 36px;
  color: white;
}

.user-info h3 {
  margin: 0 0 4px 0;
  font-size: 20px;
}

.user-info p {
  margin: 0;
  color: #888;
}
</style>
