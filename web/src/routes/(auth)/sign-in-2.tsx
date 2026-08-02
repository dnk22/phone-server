import { createFileRoute, redirect } from '@tanstack/react-router'
import { APP_ROUTES } from '@/config/routes'
import { useAuthStore } from '@/features/auth'
import { SignIn2 } from '@/features/auth/sign-in/sign-in-2'

export const Route = createFileRoute('/(auth)/sign-in-2')({
  beforeLoad: async () => {
    if (useAuthStore.getState().status === 'authenticated') {
      throw redirect({ to: APP_ROUTES.home })
    }
  },
  component: SignIn2,
})
