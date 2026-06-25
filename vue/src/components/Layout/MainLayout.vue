<template>
  <div class="layout-container">
    <el-container>
      <el-aside width="200px" class="sidebar">
        <div class="logo">
          <h1>会议助手</h1>
        </div>
        <el-menu
          :default-active="activeMenu"
          class="sidebar-menu"
          mode="vertical"
          :router="true"
        >
          <el-menu-item index="/">
            <LayoutDashboard />
            <span>主页</span>
          </el-menu-item>
          <el-menu-item index="/transcriptions">
            <Volume2 />
            <span>音频转写</span>
          </el-menu-item>
          <el-menu-item index="/voiceprints">
            <Mic />
            <span>声纹管理</span>
          </el-menu-item>
          <el-menu-item index="/minutes">
            <FileText />
            <span>会议纪要</span>
          </el-menu-item>
          <!-- <el-menu-item index="/tasks">
            <CheckSquare />
            <span>待办任务</span>
          </el-menu-item> -->
          <el-menu-item v-if="isAdmin" index="/dangze">
            <Target />
            <span>当责系统</span>
          </el-menu-item>

        </el-menu>
      </el-aside>
      <el-container>
        <el-header class="header">
          <div class="header-right">
            <el-dropdown>
              <span class="user-info">
                <User />
                <span>{{ authStore.user?.display_name || '用户' }}</span>
              </span>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item @click="navigateToProfile">
                    <span>个人资料</span>
                  </el-dropdown-item>
                  <el-dropdown-item divided @click="handleLogout">
                    <LogOut />
                    <span>退出登录</span>
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </el-header>
        <el-main class="main-content">
          <router-view />
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { LayoutDashboard, Volume2, Mic, FileText, CheckSquare, User, LogOut, Target } from 'lucide-vue-next'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const activeMenu = computed(() => route.path)

// 权限控制：只有特定账号才能看到当责系统
const ADMIN_USERNAMES = ['zpkj', 'admin'] // admin 是测试管理员账号

const isAdmin = computed(() => {
  const user = authStore.user
  if (!user) return false
  return ADMIN_USERNAMES.includes(user.username)
})

onMounted(() => {
  authStore.loadUserFromStorage()
})

function navigateToProfile() {
  router.push('/profile')
}

async function handleLogout() {
  await authStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.layout-container {
  height: 100vh;
}

.sidebar {
  background: white;
  color: #555;
}

.logo {
  padding: 20px;
  text-align: center;
  border-bottom: 1px solid #eee;
}

.logo h1 {
  font-size: 18px;
  margin: 0;
  font-weight: 600;
  color: #333;
}

.sidebar-menu {
  border-right: none;
}

.sidebar-menu :deep(.el-menu-item) {
  color: #555;
  margin: 0 10px;
  border-radius: 6px;
}

.sidebar-menu :deep(.el-menu-item:hover) {
  background: rgba(0, 0, 0, 0.05);
  color: #333;
}

.sidebar-menu :deep(.el-menu-item.is-active) {
  background: #3498db;
  color: white;
}

.header {
  background: white;
  padding: 0 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.header-right {
  display: flex;
  align-items: center;
  height: 100%;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 8px 16px;
  border-radius: 20px;
  transition: background 0.2s;
}

.user-info:hover {
  background: #f5f7fa;
}

.main-content {
  padding: 24px;
  background: #f5f7fa;
}
</style>
