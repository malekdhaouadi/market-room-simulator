import axios from 'axios'

const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
})

client.interceptors.request.use((config) => {
  const token = localStorage.getItem('pif_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

client.interceptors.response.use(
  (response) => response,
  (error) => {
    const isLoginRequest = error.config?.url?.replace(/\/+$/, '').endsWith('/auth/login')
    if (error.response?.status === 401 && !isLoginRequest) {
      localStorage.removeItem('pif_token')
      window.location.assign('/login?expired=1')
    }
    return Promise.reject(error)
  },
)

export default client
