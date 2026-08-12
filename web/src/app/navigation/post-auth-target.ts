import { APP_ROUTES, getSafeRedirectPath } from '@/config/routes'
import {
  getFirstAvailableNavigationTarget,
  isNavigationPathAvailable,
} from './navigation-route-resolver'
import { type NavigationResponse } from './navigation.types'

type ResolvePostAuthTargetOptions = {
  redirectTo?: string
  navigation: NavigationResponse
  isKnownRoute?: (pathname: string) => boolean
}

function getPathname(path: string): string {
  return path.split(/[?#]/, 1)[0] || '/'
}

function isAuthenticatedPathAvailable(
  pathname: string,
  navigation: NavigationResponse
): boolean {
  if (pathname === APP_ROUTES.cms) return true
  if (pathname === '/cms/settings' || pathname.startsWith('/cms/settings/')) {
    return true
  }
  return isNavigationPathAvailable(pathname, navigation)
}

export function resolvePostAuthTarget({
  redirectTo,
  navigation,
  isKnownRoute,
}: ResolvePostAuthTargetOptions): string {
  const safeRedirect = getSafeRedirectPath(redirectTo)
  if (safeRedirect) {
    const pathname = getPathname(safeRedirect)
    const routeExists = isKnownRoute?.(pathname) ?? true
    if (routeExists && isAuthenticatedPathAvailable(pathname, navigation)) {
      return safeRedirect
    }
  }

  return getFirstAvailableNavigationTarget(navigation) ?? APP_ROUTES.cms
}
