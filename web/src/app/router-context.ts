import { type QueryClient } from '@tanstack/react-query'
import type { useAuthStore } from '@/features/auth'

export type AppRouterContext = {
  queryClient: QueryClient
  auth: typeof useAuthStore
}
