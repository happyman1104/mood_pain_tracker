import { createApp } from 'vue'
import App from './App.vue'
import router from './router' 

// Import CSS (Pastikan file style.css ada di folder src)
import './style.css'

const app = createApp(App)

// Pasang Router
app.use(router)

// Pasang ke index.html
app.mount('#app')