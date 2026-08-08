import { Outlet, createFileRoute, redirect } from '@tanstack/react-router'
import {
  navigationMenusQueryOptions,
  resolvePostAuthTarget,
} from '@/app/navigation'
import { bootstrapAuth } from '@/features/auth'

export const Route = createFileRoute('/(auth)')({
  beforeLoad: async ({ context }) => {
    await bootstrapAuth()
    if (context.auth.getState().status !== 'authenticated') return

    const navigation = await context.queryClient.ensureQueryData(
      navigationMenusQueryOptions()
    )
    throw redirect({
      to: resolvePostAuthTarget({ navigation }),
    })
  },
  component: Outlet,
})
