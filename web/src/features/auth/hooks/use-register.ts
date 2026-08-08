import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import {
  navigationMenusQueryOptions,
  resolvePostAuthTarget,
} from '@/app/navigation'
import { toast } from 'sonner'
import { authApi } from '../api/auth.api'
import { type RegisterRequest } from '../api/auth.types'
import { useAuthStore } from '../store/auth.store'

export function useRegister() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const setAuthenticated = useAuthStore((state) => state.setAuthenticated)

  return useMutation({
    mutationFn: (payload: RegisterRequest) => authApi.register(payload),
    onSuccess: async (response, payload) => {
      queryClient.clear()
      setAuthenticated(response.user)
      const navigation = await queryClient.ensureQueryData(
        navigationMenusQueryOptions()
      )
      toast.success(`Account created for ${payload.email}.`)
      await navigate({
        to: resolvePostAuthTarget({ navigation }),
        replace: true,
      })
    },
  })
}
