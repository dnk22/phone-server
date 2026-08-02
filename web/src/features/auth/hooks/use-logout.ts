import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useLocation, useNavigate } from '@tanstack/react-router'
import { toast } from 'sonner'
import { APP_ROUTES } from '@/config/routes'
import { authApi } from '../api/auth.api'
import { useAuthStore } from '../store/auth.store'

export function useLogout() {
  const navigate = useNavigate()
  const location = useLocation()
  const queryClient = useQueryClient()
  const setUnauthenticated = useAuthStore((state) => state.setUnauthenticated)

  return useMutation({
    mutationFn: () => authApi.logout(),
    onError: () => {
      toast.error('Unable to reach the server. You have been signed out locally.')
    },
    onSettled: async () => {
      setUnauthenticated()
      queryClient.clear()
      await navigate({
        to: APP_ROUTES.signIn,
        search: { redirect: location.href },
        replace: true,
      })
    },
  })
}
