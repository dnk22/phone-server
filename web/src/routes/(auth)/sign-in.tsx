import { z } from 'zod'
import { createFileRoute, redirect } from '@tanstack/react-router'
import { APP_ROUTES } from '@/config/routes'
import { useAuthStore } from '@/features/auth'
import { SignIn } from '@/features/auth/sign-in'

const searchSchema = z.object({
  redirect: z.string().optional(),
})

export const Route = createFileRoute('/(auth)/sign-in')({
  beforeLoad: async () => {
    if (useAuthStore.getState().status === 'authenticated') {
      throw redirect({ to: APP_ROUTES.home })
    }
  },
  component: SignIn,
  validateSearch: searchSchema,
})
