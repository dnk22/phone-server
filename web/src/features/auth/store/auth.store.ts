import { create } from 'zustand'
import { type AuthUser } from '../api/auth.types'

export type AuthStatus = 'initializing' | 'authenticated' | 'unauthenticated'

type AuthState = {
  status: AuthStatus
  user: AuthUser | null
  setInitializing: () => void
  setAuthenticated: (user: AuthUser) => void
  setUnauthenticated: () => void
}

export const useAuthStore = create<AuthState>()((set) => ({
  status: 'initializing',
  user: null,
  setInitializing: () => set({ status: 'initializing', user: null }),
  setAuthenticated: (user) => set({ status: 'authenticated', user }),
  setUnauthenticated: () => set({ status: 'unauthenticated', user: null }),
}))
