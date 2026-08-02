import axios from 'axios'
import { API_TIMEOUT_MS } from '@/config/constants'
import { env } from '@/config/env'
import { useAuthStore } from '@/features/auth/store/auth.store'
import { API_ENDPOINTS } from './endpoints'

let refreshPromise: Promise<boolean> | null = null

const refreshClient = axios.create({
  baseURL: env.apiBaseUrl,
  withCredentials: true,
  timeout: API_TIMEOUT_MS,
  headers: {
    Accept: 'application/json',
    'Content-Type': 'application/json',
  },
})

export function refreshSession(): Promise<boolean> {
  refreshPromise ??= refreshClient
    .post(API_ENDPOINTS.auth.refresh)
    .then(() => true)
    .catch(() => {
      useAuthStore.getState().setUnauthenticated()
      return false
    })
    .finally(() => {
      refreshPromise = null
    })

  return refreshPromise
}
