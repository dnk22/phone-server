import { createFileRoute, redirect } from '@tanstack/react-router'
import { AuthenticatedLayout } from '@/components/layout/AuthenticatedLayout'
import { APP_ROUTES } from '@/config/routes'
import { bootstrapAuth, useAuthStore } from '@/features/auth'

export const Route = createFileRoute('/_authenticated')({
  beforeLoad: async ({ location }) => {
    await bootstrapAuth()

    if (useAuthStore.getState().status !== 'authenticated') {
      throw redirect({
        to: APP_ROUTES.signIn,
        search: { redirect: location.href },
      })
    }
  },
  component: AuthenticatedLayout,
})
