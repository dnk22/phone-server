import axios, {
  type AxiosError,
  type AxiosRequestConfig,
  type InternalAxiosRequestConfig,
} from 'axios'
import { API_TIMEOUT_MS } from '@/config/constants'
import { env } from '@/config/env'
import { AUTH_REFRESH_EXCLUDED_ENDPOINTS } from './endpoints'
import { refreshSession } from './refresh-session'

type RetriableRequestConfig = InternalAxiosRequestConfig & {
  _authRetried?: boolean
}

export const apiClient = axios.create({
  baseURL: env.apiBaseUrl,
  withCredentials: true,
  timeout: API_TIMEOUT_MS,
  headers: {
    Accept: 'application/json',
    'Content-Type': 'application/json',
  },
})

function normalizePath(url?: string): string {
  if (!url) return ''

  try {
    return new URL(url, env.apiBaseUrl).pathname.replace(/^\/api\/v1/, '')
  } catch {
    return url.replace(/^\/api\/v1/, '')
  }
}

function shouldAttemptRefresh(config?: AxiosRequestConfig, status?: number) {
  if (!config || status !== 401) return false

  const requestConfig = config as RetriableRequestConfig
  if (requestConfig._authRetried) return false

  const path = normalizePath(requestConfig.url)
  return !AUTH_REFRESH_EXCLUDED_ENDPOINTS.has(path)
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const requestConfig = error.config as RetriableRequestConfig | undefined

    if (!shouldAttemptRefresh(requestConfig, error.response?.status)) {
      return Promise.reject(error)
    }

    const refreshed = await refreshSession()
    if (!refreshed || !requestConfig) {
      return Promise.reject(error)
    }

    requestConfig._authRetried = true
    return apiClient.request(requestConfig)
  }
)
