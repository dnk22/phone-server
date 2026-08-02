import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import {
  type AuthUser,
  type ForgotPasswordRequest,
  type LoginRequest,
  type LoginResponse,
  type MessageResponse,
  type RegisterRequest,
  type RegisterResponse,
} from './auth.types'

export const authApi = {
  async forgotPassword(payload: ForgotPasswordRequest): Promise<MessageResponse> {
    const response = await apiClient.post<MessageResponse>(
      API_ENDPOINTS.auth.forgotPassword,
      payload
    )
    return response.data
  },

  async getMe(): Promise<AuthUser> {
    const response = await apiClient.get<AuthUser>(API_ENDPOINTS.auth.me)
    return response.data
  },

  async login(payload: LoginRequest): Promise<LoginResponse> {
    const response = await apiClient.post<LoginResponse>(
      API_ENDPOINTS.auth.login,
      payload
    )
    return response.data
  },

  async logout(): Promise<MessageResponse> {
    const response = await apiClient.post<MessageResponse>(
      API_ENDPOINTS.auth.logout
    )
    return response.data
  },

  async register(payload: RegisterRequest): Promise<RegisterResponse> {
    const response = await apiClient.post<RegisterResponse>(
      API_ENDPOINTS.auth.register,
      payload
    )
    return response.data
  },
}
