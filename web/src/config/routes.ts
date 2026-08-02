export const APP_ROUTES = {
  home: '/',
  signIn: '/sign-in',
  forgotPassword: '/forgot-password',
} as const

export function getSafeRedirectPath(redirectTo?: string): string {
  if (!redirectTo || !redirectTo.startsWith('/') || redirectTo.startsWith('//')) {
    return APP_ROUTES.home
  }

  return redirectTo
}
