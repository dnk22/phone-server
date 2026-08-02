import { createFileRoute, redirect } from '@tanstack/react-router'
import { APP_ROUTES } from '@/config/routes'
import { useAuthStore } from '@/features/auth'
import { ForgotPassword } from '@/features/auth/forgot-password'

export const Route = createFileRoute('/(auth)/forgot-password')({
  beforeLoad: async () => {
    if (useAuthStore.getState().status === 'authenticated') {
      throw redirect({ to: APP_ROUTES.home })
    }
  },
  component: ForgotPassword,
})
