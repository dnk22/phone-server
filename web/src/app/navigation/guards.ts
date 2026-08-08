import { redirect } from '@tanstack/react-router'
import { APP_ROUTES } from '@/config/routes'
import { bootstrapAuth } from '@/features/auth'
import { type AuthUser } from '@/features/auth/api/auth.types'
import { type AppRouterContext } from '../router-context'
import { navigationMenusQueryOptions } from './navigation.query'

export async function requireAuthenticated(
  context: AppRouterContext,
  redirectTo: string
): Promise<AuthUser> {
  await bootstrapAuth()
  const { status, user } = context.auth.getState()
  if (status !== 'authenticated' || !user) {
    throw redirect({
      to: APP_ROUTES.signIn,
      search: { redirect: redirectTo },
    })
  }
  return user
}

export async function requireSystemAdmin(
  context: AppRouterContext,
  redirectTo: string
): Promise<void> {
  const user = await requireAuthenticated(context, redirectTo)
  if (!user.is_system_admin) throw redirect({ to: '/403' })
}

export async function requireFeature(
  context: AppRouterContext,
  featureCode: string,
  redirectTo: string
): Promise<void> {
  const user = await requireAuthenticated(context, redirectTo)
  if (user.is_system_admin) return

  const navigation = await context.queryClient.ensureQueryData(
    navigationMenusQueryOptions()
  )
  if (!navigation.feature_codes.includes(featureCode)) {
    throw redirect({ to: '/403' })
  }
}
