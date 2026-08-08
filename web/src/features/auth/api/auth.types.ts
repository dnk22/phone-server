export type AuthUser = {
  id: string
  email: string
  username?: string | null
  full_name?: string | null
  is_active: boolean
  is_system_admin: boolean
}

export type LoginRequest = {
  email: string
  password: string
}

export type LoginResponse = {
  user: AuthUser
}

export type RegisterRequest = {
  email: string
  password: string
  product_code?: string
}

export type RegisterResponse = {
  user: AuthUser
}

export type ForgotPasswordRequest = {
  email: string
}

export type MessageResponse = {
  message: string
}
