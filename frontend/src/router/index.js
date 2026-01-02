import { createRouter, createWebHistory } from 'vue-router'

// --- IMPORT HALAMAN ---
import Login from '../views/Login.vue'
import Dashboard from '../views/Dashboard.vue'
import NotFound from '../views/NotFound.vue'

// Gunakan file yang sudah Anda punya (PatientForm.vue)
import PatientForm from '../views/PatientForm.vue' 

const routes = [
  // 1. Halaman Login (Publik)
  { 
    path: '/', 
    redirect: '/login' 
  },
  { 
    path: '/login', 
    name: 'login', 
    component: Login,
    meta: { requiresAuth: false } // Tidak perlu login
  },

  // 2. Dashboard Admin (TERKUNCI / WAJIB LOGIN)
  { 
    path: '/dashboard', 
    name: 'dashboard', 
    component: Dashboard,
    meta: { requiresAuth: true } // <--- Gembok Pengaman (Hanya Perawat)
  },
  
  // 3. Halaman Pasien di HP (PUBLIK / TANPA LOGIN)
  { 
    path: '/patient/:token', 
    name: 'patient',
    component: PatientForm, // Mengarah ke tampilan HP Anda
    meta: { requiresAuth: false } // <--- Pintu Terbuka (Bebas Akses untuk Pasien)
  },

  // 4. Halaman Error 404 (Jika salah ketik URL)
  { 
    path: '/:pathMatch(.*)*', 
    name: 'NotFound', 
    component: NotFound 
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// --- SATPAM PENJAGA PINTU (NAVIGATION GUARD) ---
router.beforeEach((to, from, next) => {
  // Cek apakah ada token login di memori browser
  const isAuthenticated = localStorage.getItem('token')

  // LOGIKA PENGECEKAN:
  // Jika halaman target butuh login (seperti Dashboard)...
  // TAPI user belum punya token (belum login)...
  if (to.meta.requiresAuth && !isAuthenticated) {
    // ...Tendang kembali ke halaman Login
    next('/login')
  } else {
    // Selain itu, silakan masuk (termasuk ke halaman PatientForm)
    next()
  }
})

export default router