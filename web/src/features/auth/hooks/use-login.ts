import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import { toast } from 'sonner'
import { getSafeRedirectPath } from '@/config/routes'
import { authApi } from '../api/auth.api'
import { type LoginRequest } from '../api/auth.types'
import { useAuthStore } from '../store/auth.store'

export function useLogin(redirectTo?: string) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const setAuthenticated = useAuthStore((state) => state.setAuthenticated)

  return useMutation({
    mutationFn: (payload: LoginRequest) => authApi.login(payload),
    onSuccess: async (response, payload) => {
      queryClient.clear()
      setAuthenticated(response.user)
      toast.success(`Welcome back, ${payload.email}!`)
      await navigate({
        to: getSafeRedirectPath(redirectTo),
        replace: true,
      })
    },
  })
}
