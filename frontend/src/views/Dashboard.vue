<script setup>
import { ref, onMounted, onUnmounted, computed } from 'vue'
import axios from 'axios'
import { useRouter } from 'vue-router'
import QrcodeVue from 'qrcode.vue'

// --- CHART.JS IMPORTS ---
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
} from 'chart.js'
import { Line } from 'vue-chartjs'

// Registrasi Komponen Chart
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
)

const router = useRouter()
const activeTab = ref('dashboard')

// Logika Dark Mode
const isDarkMode = ref(localStorage.getItem('theme') === 'dark')
const toggleTheme = () => {
  isDarkMode.value = !isDarkMode.value
  localStorage.setItem('theme', isDarkMode.value ? 'dark' : 'light')
}

const logs = ref([])
const showModal = ref(false)         // Modal Tambah Pasien
const showChartModal = ref(false)    // Modal Analitik Dokter
const newPatient = ref({ 
  name: '', 
  room_number: '', 
  age: '', 
  gender: 'L', 
  diagnosis: '', 
  doctor_name: '' 
})
const generatedQr = ref(null)
let intervalId = null

// Data untuk Grafik
const chartData = ref({
  labels: [],
  datasets: []
})
const chartOptions = ref({
  responsive: true,
  maintainAspectRatio: false,
  scales: {
    y: { min: 0, max: 10, title: { display: true, text: 'Tingkat Nyeri (0-10)' } }
  }
})
const selectedPatientName = ref('')

// UPDATE: Ganti jadi path relatif agar bisa diakses via Ngrok/Network
const API_URL = "/api" 
// Jika nanti mau di-online-kan via Ngrok dan build static, ganti baris atas jadi:
// const API_URL = "/api"

// --- SETUP ---
onMounted(() => {
  if (!localStorage.getItem('token')) router.push('/login')
  fetchLogs()
  intervalId = setInterval(fetchLogs, 2000)
  
  // Jalankan jam setiap detik
  setInterval(updateTime, 1000)
})

onUnmounted(() => clearInterval(intervalId))

const getAuth = () => ({ headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } })

// --- LOGIKA NOTIFIKASI & ALARM ---
const notificationPermission = ref(Notification.permission) // Cek status izin saat ini
const notifiedLogIds = ref(new Set()) // Menyimpan ID log yang sudah dinotifikasi
const isNotificationEnabled = ref(Notification.permission === 'granted')

const toggleNotifications = async () => {
  // KASUS 1: Jika belum ada izin, minta izin dulu
  if (notificationPermission.value !== 'granted') {
    const permission = await Notification.requestPermission()
    notificationPermission.value = permission
    
    if (permission === 'granted') {
      isNotificationEnabled.value = true // Otomatis nyalakan
      new Notification("Notifikasi Aktif", { body: "Sistem akan memberi peringatan darurat." })
    } else {
      alert("Izin notifikasi ditolak oleh browser.")
    }
  } 
  // KASUS 2: Izin sudah ada, tinggal ON/OFF (Mute/Unmute)
  else {
    isNotificationEnabled.value = !isNotificationEnabled.value 
  }
}

const checkAlarm = (data) => {
  const audio = document.getElementById('alarmAudio')
  if (!audio) return

  // Filter mana yang darurat
  const criticalLogs = data.filter(log => log.pain_level > 7 && !log.is_handled)

  if (criticalLogs.length > 0) {
    // A. Bunyikan Alarm Audio
    if (audio.paused) audio.play().catch(e => console.log(e))
    
    // B. Kirim Notifikasi Desktop
    if (notificationPermission.value === 'granted' && isNotificationEnabled.value) {
      criticalLogs.forEach(log => {
        if (!notifiedLogIds.value.has(log.id)) {
          new Notification(`⚠️ DARURAT: ${log.patient_name}`, {
            body: `Kamar ${log.room_number} - Nyeri Level ${log.pain_level}`,
            requireInteraction: true
          })
          notifiedLogIds.value.add(log.id)
        }
      })
    }
  } else {
    audio.pause()
    audio.currentTime = 0
  }
}

const playAlarm = () => {
  const audio = document.getElementById('alarmAudio')
  if(audio) audio.play().catch(e => console.error(e))
}

const fetchLogs = async () => {
  try {
    const res = await axios.get(`${API_URL}/dashboard/logs`, getAuth())
    const data = Array.isArray(res.data) ? res.data : []
    logs.value = data
    checkAlarm(data)
  } catch (e) { console.error(e) }
}

const markAsHandled = async (logId) => {
  try {
    await axios.put(`${API_URL}/logs/${logId}/handle`, {}, getAuth())
    const targetLog = logs.value.find(l => l.id === logId)
    if (targetLog) targetLog.is_handled = true
    checkAlarm(logs.value)
  } catch (e) { alert("Gagal update status."); console.error(e) }
}

// --- FITUR BARU: LIHAT GRAFIK PASIEN ---
const viewPatientChart = async (patientId, patientName) => {
  selectedPatientName.value = patientName
  try {
    const res = await axios.get(`${API_URL}/patients/${patientId}/history`, getAuth())
    const history = res.data
    const labels = history.map(h => new Date(h.created_at).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'}))
    const dataPoints = history.map(h => h.pain_level)

    chartData.value = {
      labels: labels,
      datasets: [
        {
          label: 'Tingkat Nyeri',
          backgroundColor: '#ef4444',
          borderColor: '#ef4444',
          data: dataPoints,
          tension: 0.3,
          pointRadius: 5
        }
      ]
    }
    showChartModal.value = true
  } catch (e) {
    alert("Gagal memuat riwayat pasien.")
  }
}

// --- LAIN-LAIN ---
const handleRegister = async () => {
  try {
    const res = await axios.post(`${API_URL}/patients`, newPatient.value, getAuth())
    generatedQr.value = res.data
    alert('Pasien Terdaftar!')
  } catch (e) { alert('Gagal Mendaftar') }
}

const handleLogout = () => {
  localStorage.clear()
  router.push('/login')
}

const deletePatient = async (patientId) => {
  if(!confirm("Yakin ingin memulangkan pasien ini? Data akan dihapus permanen.")) return;
  try {
    await axios.delete(`${API_URL}/patients/${patientId}`, getAuth())
    fetchLogs()
    alert("Pasien berhasil dipulangkan.")
  } catch (e) { alert("Gagal menghapus data.") }
}

const uniquePatients = computed(() => {
  const map = new Map()
  logs.value.forEach(l => map.set(l.patient_name, l))
  return Array.from(map.values())
})

const criticalCount = computed(() => logs.value.filter(l => l.pain_level > 7 && !l.is_handled).length)

const downloadReport = async () => {
  try {
    const response = await axios.get(`${API_URL}/export/xlsx`, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
      responseType: 'blob',
    })
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `Laporan_Medis_${new Date().toISOString().slice(0,10)}.xlsx`)
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  } catch (e) {
    alert("Gagal mendownload laporan.")
    console.error(e)
  }
}

// State untuk Modal Kartu Pasien
const showPatientCard = ref(false)
const selectedPatient = ref(null)

const openPatientCard = (patientData) => {
  selectedPatient.value = patientData
  showPatientCard.value = true
}

// --- FITUR JAM DIGITAL ---
const currentTime = ref(new Date().toLocaleTimeString('id-ID'))
const updateTime = () => {
  currentTime.value = new Date().toLocaleTimeString('id-ID', { 
    hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' 
  })
}

// --- FITUR SEARCH BAR ---
const searchQuery = ref('') 

// Filter Otomatis
const filteredLogs = computed(() => {
  if (!searchQuery.value) return logs.value
  const query = searchQuery.value.toLowerCase()
  return logs.value.filter(log => 
    log.patient_name.toLowerCase().includes(query) || 
    log.room_number.toString().includes(query)
  )
})

const filteredPatients = computed(() => {
  if (!searchQuery.value) return uniquePatients.value
  const query = searchQuery.value.toLowerCase()
  return uniquePatients.value.filter(p => 
    p.patient_name.toLowerCase().includes(query) || 
    p.room_number.toString().includes(query)
  )
})
</script>

<template>
  <div class="dashboard-layout" :class="{ 'dark-mode': isDarkMode }">
    <audio id="alarmAudio" loop>
      <source src="https://assets.mixkit.co/active_storage/sfx/2869/2869-preview.mp3" type="audio/mpeg">
    </audio>

    <aside class="sidebar">
      <div class="sidebar-header">
        <h1> MediCare</h1>
      </div>
      <div class="sidebar-menu">
        <button :class="['menu-item', activeTab === 'dashboard' ? 'active' : '']" @click="activeTab = 'dashboard'">
          <span class="icon">📋</span> Dashboard
        </button>
        <button :class="['menu-item', activeTab === 'patients' ? 'active' : '']" @click="activeTab = 'patients'">
          <span class="icon">👥</span> Data Pasien
        </button>
      </div>
      <div class="sidebar-footer">
        <button class="menu-item logout" @click="handleLogout">
          <span class="icon">🚪</span> Logout
        </button>
      </div>
    </aside>

    <main class="main-content">
      <div class="content-header">
        <div>
          <h2>{{ activeTab === 'dashboard' ? 'Monitoring Pasien' : 'Database Pasien' }}</h2>
          <p style="margin: 0;">Selamat datang, Perawat Jaga</p>
        </div>
        <div class="header-actions"> 
            <div class="digital-clock">
              🕒 {{ currentTime }}
            </div>
            
            <div class="action-divider"></div>
            
            <button class="btn-action" 
                    @click="toggleNotifications"
                    :style="{ 
                      background: isNotificationEnabled ? '#dcfce7' : '#f1f5f9', 
                      color: isNotificationEnabled ? '#166534' : '#64748b',
                      border: isNotificationEnabled ? '1px solid #bbf7d0' : '1px solid transparent'
                    }">
              {{ isNotificationEnabled ? '🔔 Notif ON' : '🔕 Notif OFF' }}
            </button>
            <button class="btn-action btn-sound" @click="playAlarm">
              🔊 Tes Suara
            </button>
            <button class="btn-action btn-download" @click="downloadReport">
              📥 Download
            </button>
            <button v-if="activeTab === 'dashboard'" class="btn-action btn-add" @click="showModal = true">
              ➕ Pasien Baru
            </button>
            
            <div class="action-divider"></div>
            
            <button class="btn-theme" @click="toggleTheme">
              {{ isDarkMode ? '☀️' : '🌙' }}
            </button>
        </div>
      </div>

      <div v-if="activeTab === 'dashboard'" class="dashboard-container">
        <div class="stats-grid">
           <div class="stat-card primary">
            <div class="stat-icon">🛌</div>
            <div class="stat-info">
              <h3>{{ uniquePatients.length }}</h3>
              <p>Pasien Terdaftar</p>
            </div>
          </div>
          <div class="stat-card danger">
            <div class="stat-icon">⚠️</div>
            <div class="stat-info">
              <h3>{{ criticalCount }}</h3>
              <p>Laporan Kritis</p>
            </div>
          </div>
        </div>

        <div v-if="showModal" class="modal-overlay">
           <div class="form-wrapper" style="position: relative;">
            <button @click="showModal = false" 
                    style="position: absolute; top: 15px; right: 15px; background: none; border: none; font-size: 1.5rem; cursor: pointer; color: #64748b; font-weight: bold;">
            ✖
            </button>
            <h3>Registrasi Pasien</h3>
            <div style="display: flex; gap: 20px; flex-wrap: wrap;">
              <form @submit.prevent="handleRegister" style="flex: 1; min-width: 300px; display: flex; flex-direction: column; gap: 10px;">
                <input v-model="newPatient.name" class="input-modern" placeholder="Nama Pasien" required>
  
                <div style="display: flex; gap: 10px;">
                  <input v-model="newPatient.age" type="number" class="input-modern" placeholder="Umur" style="width: 90px;" required>
                  <select v-model="newPatient.gender" class="input-modern" required>
                    <option value="L">Laki-laki</option>
                    <option value="P">Perempuan</option>
                  </select>
                </div>

                <input v-model="newPatient.room_number" class="input-modern" placeholder="Nomor Kamar" required>
                <input v-model="newPatient.diagnosis" class="input-modern" placeholder="Diagnosa (Cth: Demam Berdarah)" required>
                <input v-model="newPatient.doctor_name" class="input-modern" placeholder="Dokter Penanggung Jawab" required>
  
                <button type="submit" class="btn-primary">Generate QR</button>
                <button type="button" @click="showModal = false" class="btn-cancel">Batal</button>
              </form>
              <div v-if="generatedQr" style="text-align: center; flex: 1;">
                <qrcode-vue :value="generatedQr.qr_url" :size="120" level="H" />
                <p style="font-weight: bold; margin: 10px 0;">{{ generatedQr.data.name }}</p>
                <a :href="generatedQr.qr_url" target="_blank" style="color: var(--primary);">Buka Link</a>
              </div>
            </div>
          </div>
        </div>

        <div class="search-wrapper">
          <span class="search-icon">🔍</span>
          <input v-model="searchQuery" class="search-input" placeholder="Cari nama pasien atau nomor kamar..." />
        </div>

        <div class="table-container">
          <table class="modern-table">
            <thead><tr><th>Waktu</th><th>Pasien</th><th>Kamar</th><th>Nyeri</th><th>Mood</th><th>Catatan</th></tr></thead>
            <tbody>
              <tr v-for="log in filteredLogs" :key="log.id" :class="{ 'row-darurat': log.pain_level > 7 && !log.is_handled }">
                <td>{{ new Date(log.created_at).toLocaleTimeString() }}</td>
                <td style="font-weight: bold;">{{ log.patient_name }}</td>
                <td><span class="badge-room">{{ log.room_number }}</span></td>
                <td>
                  <div style="display: flex; align-items: center; gap: 10px;">
                    <div class="progress-bar">
                      <div :style="{ width: log.pain_level * 10 + '%', background: log.pain_level > 7 ? '#ef233c' : '#4361ee' }"></div>
                    </div>
                    {{ log.pain_level }}
                  </div>
                </td>
                <td>{{ log.mood }}</td>
                <td>
                  <div style="display: flex; justify-content: space-between; align-items: center; gap: 10px;">
                      <span style="font-size: 0.9rem;">{{ log.notes }}</span>
                      <button v-if="!log.is_handled" 
                              @click="markAsHandled(log.id)" 
                              :style="{ 
                                background: log.pain_level > 7 ? '#ef4444' : '#10b981',
                                color: 'white', border: 'none', padding: '5px 10px', 
                                borderRadius: '5px', cursor: 'pointer', fontWeight: 'bold' 
                              }">
                          {{ log.pain_level > 7 ? 'Tangani Darurat' : '✅ Terima' }}
                        </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
          <div v-if="filteredLogs.length === 0" style="text-align: center; padding: 20px; color: #64748b;">
            Tidak ada data pasien yang ditemukan.
          </div>
        </div>
      </div>

      <div v-else>
        <div class="search-wrapper">
          <span class="search-icon">🔍</span>
          <input v-model="searchQuery" class="search-input" placeholder="Cari database pasien..." />
        </div>

        <div class="table-container">
          <table class="modern-table">
            <thead><tr><th>Nama Pasien</th><th>Kamar</th><th>Kondisi Terakhir</th><th>Aksi</th></tr></thead>
            <tbody>
              <tr v-for="p in filteredPatients" :key="p.id">
                <td style="font-weight: bold; cursor: pointer; color: #4361ee;" 
                    @click="openPatientCard(p)" title="Klik untuk lihat detail">
                    {{ p.patient_name }} 
                    <span style="font-size: 0.8rem; color: #64748b; font-weight: normal; display: block;">
                    {{ p.patient_diagnosis }}
                    </span>
                </td>
                <td><span class="badge-room">{{ p.room_number }}</span></td>
                <td>{{ p.mood }}</td>
                <td>
                  <div style="display: flex; gap: 10px;">
                    <button @click="viewPatientChart(p.patient_id, p.patient_name)" 
                            style="background: #3b82f6; color: white; border: none; padding: 5px 10px; border-radius: 5px; cursor: pointer;">
                      📊 Analisa
                    </button>
                    <button @click="deletePatient(p.patient_id)" 
                            style="background: #ef4444; color: white; border: none; padding: 5px 10px; border-radius: 5px; cursor: pointer;">
                      🗑️ Pulangkan
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div v-if="showChartModal" class="modal-overlay" @click.self="showChartModal = false">
        <div class="chart-wrapper">
          <div style="display:flex; justify-content:space-between; margin-bottom:20px;">
            <h3>📈 Riwayat Medis: {{ selectedPatientName }}</h3>
            <button @click="showChartModal = false" style="background:none; border:none; font-size:1.5rem; cursor:pointer;">✖</button>
          </div>
          <div style="height: 300px;">
            <Line :data="chartData" :options="chartOptions" />
          </div>
          <p style="text-align: center; color: #64748b; margin-top: 10px; font-size: 0.9rem;">
            Grafik menunjukkan fluktuasi tingkat nyeri pasien dari waktu ke waktu.
          </p>
        </div>
      </div>

      <div v-if="showPatientCard" class="modal-overlay" @click.self="showPatientCard = false">
        <div class="card-wrapper" style="padding: 0; border-radius: 20px; width: 400px; overflow: hidden; box-shadow: 0 20px 50px rgba(0,0,0,0.2);">
    
          <div style="background: linear-gradient(135deg, #4361ee, #3a0ca3); padding: 20px; color: white; text-align: center;">
            <div style="font-size: 4rem; margin-bottom: 10px;">{{ selectedPatient.patient_gender === 'L' ? '👨‍🦱' : '👩‍🦰' }}</div>
            <h2 style="margin: 0;">{{ selectedPatient.patient_name }}</h2>
            <p style="opacity: 0.8;">{{ selectedPatient.patient_age }} Tahun • Kamar {{ selectedPatient.room_number }}</p>
          </div>

          <div style="padding: 25px;">
            <div style="margin-bottom: 15px;">
              <label style="font-size: 0.85rem; color: #64748b; font-weight: bold;">DIAGNOSA MEDIS</label>
              <div style="font-size: 1.2rem; font-weight: bold; margin-top: 5px;">
                {{ selectedPatient.patient_diagnosis || '(Belum diisi)'}}</div>
            </div>

            <div style="margin-bottom: 25px;">
              <label style="font-size: 0.85rem; color: #64748b; font-weight: bold;">DOKTER PENANGGUNG JAWAB</label>
              <div style="font-size: 1.1rem; margin-top: 5px;">
                🩺 {{ selectedPatient.patient_doctor ? 'dr. ' + selectedPatient.patient_doctor : '(Belum ditentukan)' }}
              </div>
            </div>

            <button @click="showPatientCard = false" style="width: 100%; padding: 12px; border: 1px solid #e2e8f0; background: white; border-radius: 10px; cursor: pointer; font-weight: bold; color: #334155;">
              Tutup Kartu
            </button>
          </div>
        </div>
      </div>
    </main>
    <nav class="mobile-nav">
      <button :class="['nav-item', activeTab === 'dashboard' ? 'active' : '']" @click="activeTab = 'dashboard'">
        <span class="nav-icon">📋</span>
        <span class="nav-label">Home</span>
      </button>
      
      <div class="nav-center-btn" @click="showModal = true">
        <span class="plus-icon">➕</span>
      </div>

      <button :class="['nav-item', activeTab === 'patients' ? 'active' : '']" @click="activeTab = 'patients'">
        <span class="nav-icon">👥</span>
        <span class="nav-label">Pasien</span>
      </button>
    </nav>
  </div>
</template>

<style scoped>
.chart-wrapper {
  background: white;
  padding: 30px;
  border-radius: 20px;
  width: 90%;
  max-width: 800px; 
  box-shadow: 0 20px 50px rgba(0,0,0,0.1);
}
/* Memastikan chart wrapper juga gelap saat dark mode */
:global(.dark-mode) .chart-wrapper {
  background: #1e293b;
  color: white;
}
</style>