export const APP_ROUTES = {
  home: '/',
  cms: '/cms',
  signIn: '/sign-in',
  forgotPassword: '/forgot-password',
} as const

export function getSafeRedirectPath(redirectTo?: string): string | null {
  if (
    !redirectTo ||
    !redirectTo.startsWith('/') ||
    redirectTo.startsWith('//')
  ) {
    return null
  }

  return redirectTo
}
