<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import axios from 'axios'

const route = useRoute()
const token = route.params.token
const patient = ref(null)
const errorMsg = ref('')

// Data Input
const mood = ref('')
const pain = ref(0)
const notes = ref('')

// Status Real-time
const isWaiting = ref(false)
const nurseResponded = ref(false)
const activeLogId = ref(null)
let pollingInterval = null

// --- DATA QUICK ACTIONS (TOMBOL CEPAT) ---
const quickActions = [
  { label: 'Infus Habis' },
  { label: 'Bantu ke Toilet' },
  { label: 'Minta Minum' },
  { label: 'Kedinginan' }
]

const API_URL = "http://127.0.0.1:8000/api"

// 1. Cek Token
onMounted(async () => {
  try {
    const res = await axios.get(`${API_URL}/auth/verify/${token}`)
    if (res.data && res.data.name) {
        patient.value = res.data
    } else {
        errorMsg.value = "Data pasien tidak valid."
    }
  } catch (e) { 
    errorMsg.value = "Token QR Code Salah atau Kadaluarsa."
  }
})

onUnmounted(() => { if (pollingInterval) clearInterval(pollingInterval) })

// 2. Fungsi Kirim Laporan
const sendReport = async (p, m, n) => {
  // Validasi: Jika mood kosong, kita isi default '😐' agar Quick Action tetap jalan
  const finalMood = m || '😐'
  
  // Validasi Darurat
  if (!m && p < 8 && !n) return alert('Pilih perasaan anda dulu!')

  isWaiting.value = true
  nurseResponded.value = false

  try {
      const res = await axios.post(`${API_URL}/logs/${token}`, { 
        pain_level: p, 
        mood: finalMood, 
        notes: n || '-' // Kirim strip jika catatan kosong
      })

      if (res.data.log_id) {
        activeLogId.value = res.data.log_id
        pollingInterval = setInterval(checkStatus, 2000)
      } else {
        alert("Laporan Terkirim")
        isWaiting.value = false
      }

  } catch (e) { 
    alert("Gagal kirim data.") 
    isWaiting.value = false
  }
}

// 3. Fungsi Khusus Tombol Cepat
const triggerQuickAction = (label) => {
  // Otomatis isi catatan dengan label tombol
  notes.value = `[PESAN CEPAT] ${label}`
  // Langsung kirim (gunakan mood yang ada, atau default netral)
  sendReport(pain.value, mood.value, notes.value)
}

// 4. Cek Status
const checkStatus = async () => {
  if (!activeLogId.value) return
  try {
    const res = await axios.get(`${API_URL}/logs/${activeLogId.value}/status`)
    if (res.data.is_handled) {
      nurseResponded.value = true
      isWaiting.value = false
      clearInterval(pollingInterval)
      activeLogId.value = null
      setTimeout(() => {
        nurseResponded.value = false
        pain.value = 0
        mood.value = ''
        notes.value = ''
      }, 5000)
    }
  } catch (e) { console.error(e) }
}
</script>

<template>
  <div class="patient-container">
    
    <div v-if="errorMsg" class="card error-card"><h3>❌ {{ errorMsg }}</h3></div>

    <div v-else-if="isWaiting" class="card status-card waiting">
      <div class="pulse-icon">📡</div>
      <h2>Pesan Terkirim!</h2>
      <p>Menunggu konfirmasi perawat...</p>
      <div class="loading-bar"></div>
    </div>

    <div v-else-if="nurseResponded" class="card status-card success">
      <div class="icon">👩‍⚕️</div>
      <h2>Perawat Datang!</h2>
      <p>Permintaan Anda sedang diproses.</p>
    </div>

    <div v-else-if="patient" class="form-wrapper">
      <div class="header">
        <h3>Halo, {{ patient?.name }}</h3>
        <p>Butuh bantuan apa?</p>
      </div>

      <button @click="sendReport(10, '😡', 'DARURAT - BUTUH BANTUAN')" class="btn-panic">
        🚨 TOMBOL DARURAT
      </button>

      <div class="card">
        <label>Perasaan Anda:</label>
        <div class="mood-selector">
          <div v-for="m in ['😁','🙂','😐','😢','😡']" :key="m" 
               @click="mood = m" 
               :class="['mood-item', mood === m ? 'selected' : '']">
            {{ m }}
          </div>
        </div>

        <label>Tingkat Nyeri: <strong>{{ pain }}</strong></label>
        <input type="range" v-model.number="pain" min="0" max="10" 
               :style="{ accentColor: pain > 7 ? 'red' : '#4361ee' }">

        <label>Pesan Cepat (Klik langsung kirim):</label>
        <div class="quick-grid">
          <button v-for="action in quickActions" :key="action.label"
                  @click="triggerQuickAction(action.label)"
                  class="btn-quick">
            <span class="q-icon">{{ action.icon }}</span>
            <span class="q-label">{{ action.label }}</span>
          </button>
        </div>

        <label>Atau tulis sendiri:</label>
        <textarea v-model="notes" class="input-modern" placeholder="Ketik pesan..."></textarea>
        
        <button @click="sendReport(pain, mood, notes)" class="btn-primary">
          Kirim Laporan
        </button>
      </div>
    </div>

    <div v-else style="text-align: center; padding: 50px;">⏳ Memuat...</div>
  </div>
</template>

<style scoped>
.patient-container { 
  max-width: 500px; margin: 0 auto; padding: 20px; 
  font-family: 'Poppins', sans-serif; color: #1e293b;
}
.header { text-align: center; margin-bottom: 20px; }
.card {
  background: white; padding: 25px; border-radius: 20px;
  box-shadow: 0 10px 30px rgba(0,0,0,0.1); border: 1px solid #f1f5f9;
}

/* TOMBOL CEPAT (BARU) */
.quick-grid {
  display: grid;
  grid-template-columns: 1fr 1fr; /* 2 Kolom */
  gap: 10px;
  margin-bottom: 20px;
}
.btn-quick {
  background: #f8fafc; border: 1px solid #e2e8f0;
  border-radius: 12px; padding: 15px; cursor: pointer;
  display: flex; flex-direction: column; align-items: center;
  transition: all 0.2s;
}
.btn-quick:active { transform: scale(0.95); background: #e0f2fe; }
.q-icon { font-size: 1.5rem; margin-bottom: 5px; }
.q-label { font-size: 0.85rem; font-weight: 600; color: #334155; }

/* Styles Lainnya Tetap Sama */
.btn-panic { 
  width: 100%; background: linear-gradient(45deg, #ef4444, #b91c1c); 
  color: white; padding: 20px; border: none; border-radius: 15px; 
  font-weight: 800; font-size: 1.2rem; margin-bottom: 25px; cursor: pointer;
  animation: heartbeat 2s infinite;
}
.mood-selector { display: flex; justify-content: space-between; margin: 10px 0 20px 0; }
.mood-item { font-size: 2rem; opacity: 0.3; transition: 0.2s; }
.mood-item.selected { opacity: 1; transform: scale(1.3); }
input[type=range] { width: 100%; margin: 10px 0 20px 0; }
.input-modern { width: 100%; padding: 12px; border: 1px solid #cbd5e1; border-radius: 10px; margin-bottom: 20px; }
.btn-primary { width: 100%; background: #4361ee; color: white; padding: 15px; border: none; border-radius: 10px; font-weight: bold; font-size: 1rem; }
.status-card { text-align: center; padding: 40px 20px; }
.status-card.waiting { border-top: 5px solid #f59e0b; }
.status-card.success { border-top: 5px solid #10b981; }
.pulse-icon { font-size: 4rem; animation: pulse 2s infinite; }
.icon { font-size: 4rem; }
@keyframes heartbeat { 0% { transform: scale(1); } 5% { transform: scale(1.02); } 10% { transform: scale(1); } }
@keyframes pulse { 0% { opacity: 0.6; } 50% { opacity: 1; } 100% { opacity: 0.6; } }
.loading-bar { height: 5px; background: #eee; margin-top: 15px; position: relative; overflow: hidden; }
.loading-bar::after { content:''; position: absolute; width: 50%; height: 100%; background: #f59e0b; animation: load 1s infinite; }
@keyframes load { 0% { left: -50%; } 100% { left: 100%; } }
.error-card { color: red; text-align: center; }
</style>