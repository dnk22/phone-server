import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate, useRouter } from '@tanstack/react-router'
import {
  navigationMenusQueryOptions,
  resolvePostAuthTarget,
} from '@/app/navigation'
import { toast } from 'sonner'
import { authApi } from '../api/auth.api'
import { type LoginRequest } from '../api/auth.types'
import { useAuthStore } from '../store/auth.store'

export function useLogin(redirectTo?: string) {
  const navigate = useNavigate()
  const router = useRouter()
  const queryClient = useQueryClient()
  const setAuthenticated = useAuthStore((state) => state.setAuthenticated)

  return useMutation({
    mutationFn: (payload: LoginRequest) => authApi.login(payload),
    onSuccess: async (response, payload) => {
      queryClient.clear()
      setAuthenticated(response.user)
      const navigation = await queryClient.ensureQueryData(
        navigationMenusQueryOptions()
      )
      const target = resolvePostAuthTarget({
        redirectTo,
        navigation,
        isKnownRoute: (pathname) => {
          const matches = router.matchRoutes(pathname)
          const finalMatch = matches[matches.length - 1]
          const normalize = (value: string) => value.replace(/\/+$/, '') || '/'
          return finalMatch
            ? normalize(finalMatch.pathname) === normalize(pathname)
            : false
        },
      })
      toast.success(`Welcome back, ${payload.email}!`)
      await navigate({
        to: target,
        replace: true,
      })
    },
  })
}
