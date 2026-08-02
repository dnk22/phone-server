export const API_ENDPOINTS = {
  auth: {
    forgotPassword: '/auth/forgot-password',
    login: '/auth/login',
    logout: '/auth/logout',
    me: '/auth/me',
    refresh: '/auth/refresh',
    register: '/auth/register',
  },
} as const

export const AUTH_REFRESH_EXCLUDED_ENDPOINTS = new Set<string>([
  API_ENDPOINTS.auth.forgotPassword,
  API_ENDPOINTS.auth.login,
  API_ENDPOINTS.auth.logout,
  API_ENDPOINTS.auth.refresh,
  API_ENDPOINTS.auth.register,
])
