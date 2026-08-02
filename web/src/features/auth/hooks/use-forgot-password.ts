import { useMutation } from '@tanstack/react-query'
import { toast } from 'sonner'
import { authApi } from '../api/auth.api'
import { type ForgotPasswordRequest } from '../api/auth.types'
import { GENERIC_FORGOT_PASSWORD_MESSAGE } from '../auth.constants'

export function useForgotPassword() {
  return useMutation({
    mutationFn: (payload: ForgotPasswordRequest) =>
      authApi.forgotPassword(payload),
    onSuccess: (response) => {
      toast.success(response.message || GENERIC_FORGOT_PASSWORD_MESSAGE)
    },
  })
}
