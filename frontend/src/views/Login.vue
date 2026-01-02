<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'

const router = useRouter()

// Mode: true = Login, false = Register
const isLoginMode = ref(true)

// Data Form
const username = ref('')
const password = ref('')
const fullName = ref('') // Khusus Register

// Status
const errorMessage = ref('')
const successMessage = ref('')
const isLoading = ref(false)

// --- KONFIGURASI API (UPDATE PENTING) ---
// Gunakan '/api' agar otomatis menyesuaikan dengan domain (localhost atau Ngrok)
const API_URL = "/api"

// --- FUNGSI RESET FORM SAAT GANTI MODE ---
const toggleMode = () => {
  isLoginMode.value = !isLoginMode.value
  errorMessage.value = ''
  successMessage.value = ''
  username.value = ''
  password.value = ''
  fullName.value = ''
}

// --- FUNGSI UTAMA (LOGIN & REGISTER) ---
const handleSubmit = async () => {
  errorMessage.value = ''
  successMessage.value = ''
  isLoading.value = true

  try {
    if (isLoginMode.value) {
      // --- LOGIKA LOGIN ---
      const formData = new FormData()
      formData.append('username', username.value)
      formData.append('password', password.value)

      // UPDATE: Menggunakan API_URL relatif
      const res = await axios.post(`${API_URL}/token`, formData)
      
      localStorage.setItem('token', res.data.access_token)
      router.push('/dashboard')

    } else {
      // --- LOGIKA REGISTER ---
      // UPDATE: Menggunakan API_URL relatif
      await axios.post(`${API_URL}/register`, {
        username: username.value,
        password: password.value,
        full_name: fullName.value
      })
      
      // Jika sukses
      successMessage.value = 'Akun berhasil dibuat! Silakan Login.'
      setTimeout(() => {
        isLoginMode.value = true // Otomatis pindah ke login
        username.value = ''
        password.value = ''
      }, 1500)
    }

  } catch (error) {
    console.error(error)
    if (error.response && error.response.data.detail) {
      errorMessage.value = error.response.data.detail
    } else {
      errorMessage.value = 'Terjadi kesalahan sistem / Koneksi Gagal.'
    }
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
  <div class="login-container">
    <div class="login-card">
      <div class="brand">
        <h1>🏥 MediCare</h1>
        <p>{{ isLoginMode ? 'Masuk ke Sistem Monitoring' : 'Pendaftaran Perawat Baru' }}</p>
      </div>

      <form @submit.prevent="handleSubmit">
        
        <div v-if="!isLoginMode" class="input-group slide-in">
          <label>Nama Lengkap</label>
          <input v-model="fullName" type="text" placeholder="Contoh: Ners Siti" required class="input-modern" />
        </div>

        <div class="input-group">
          <label>Username</label>
          <input v-model="username" type="text" placeholder="Username" required class="input-modern" />
        </div>

        <div class="input-group">
          <label>Password</label>
          <input v-model="password" type="password" placeholder="Password" required class="input-modern" />
        </div>

        <p v-if="errorMessage" class="msg error">{{ errorMessage }}</p>
        <p v-if="successMessage" class="msg success">{{ successMessage }}</p>

        <button type="submit" class="btn-primary" :disabled="isLoading">
          {{ isLoading ? 'Memproses...' : (isLoginMode ? 'Masuk Sekarang' : 'Daftar Akun') }}
        </button>
      </form>

      <div class="toggle-link">
        <p>
          {{ isLoginMode ? 'Belum punya akun?' : 'Sudah punya akun?' }}
          <span @click="toggleMode">
            {{ isLoginMode ? 'Daftar di sini' : 'Login di sini' }}
          </span>
        </p>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Gunakan Style yang sama persis dengan sebelumnya */
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #e0c3fc 0%, #8ec5fc 100%);
}

.login-card {
  background: rgba(255, 255, 255, 0.9); /* Sedikit lebih solid */
  backdrop-filter: blur(10px);
  padding: 40px;
  border-radius: 20px;
  box-shadow: 0 10px 30px rgba(0,0,0,0.1);
  width: 100%;
  max-width: 400px;
  text-align: center;
  border: 1px solid white;
  transition: height 0.3s ease;
}

.brand h1 {
  background: linear-gradient(45deg, #4361ee, #3a0ca3);
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
  font-size: 2rem;
  margin-bottom: 5px;
}

.brand p { color: #64748b; margin-bottom: 30px; font-size: 0.9rem; }

.input-group { text-align: left; margin-bottom: 15px; }
.input-group label { display: block; margin-bottom: 5px; font-weight: 500; color: #334155; font-size: 0.9rem; }

.input-modern {
  width: 100%; padding: 12px;
  background: #f8fafc; border: 1px solid #cbd5e1;
  border-radius: 8px; font-size: 1rem; transition: all 0.2s;
}
.input-modern:focus { outline: none; border-color: #4361ee; background: white; }

.btn-primary {
  background: linear-gradient(45deg, #4361ee, #3a0ca3);
  color: white; width: 100%; padding: 12px;
  border: none; border-radius: 8px; font-weight: 600;
  cursor: pointer; margin-top: 10px; transition: transform 0.2s;
}
.btn-primary:hover { transform: translateY(-2px); }
.btn-primary:disabled { background: #94a3b8; cursor: not-allowed; }

.toggle-link { margin-top: 20px; font-size: 0.9rem; color: #64748b; }
.toggle-link span { color: #4361ee; font-weight: 600; cursor: pointer; margin-left: 5px; }
.toggle-link span:hover { text-decoration: underline; }

.msg { font-size: 0.9rem; margin-bottom: 10px; font-weight: 500; }
.msg.error { color: #ef4444; }
.msg.success { color: #10b981; }

/* Animasi Muncul */
@keyframes slideIn {
  from { opacity: 0; transform: translateY(-10px); }
  to { opacity: 1; transform: translateY(0); }
}
.slide-in { animation: slideIn 0.3s ease-out; }
</style>