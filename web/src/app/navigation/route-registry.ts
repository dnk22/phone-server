import { type LinkProps } from '@tanstack/react-router'
import {
  type NavigationMenuItem,
  type NavigationResponse,
} from './navigation.types'

type MenuRouteDefinition = {
  to: LinkProps['to']
}

export const menuRouteRegistry = {
  'admin.users': { to: '/cms/users' },
  'admin.products': { to: '/cms/products' },
  'admin.features': { to: '/cms/features' },
  'admin.plans': { to: '/cms/plans' },
  'admin.subscriptions': { to: '/cms/subscriptions' },
  'admin.menu-groups': { to: '/cms/menu-groups' },
  'admin.menus': { to: '/cms/menus' },
  'auto.workflow': { to: '/cms/automation/workflows' },
  'media.workflow': { to: '/cms/multimedia/workflows' },
} as const satisfies Record<string, MenuRouteDefinition>

export type MenuRoute =
  (typeof menuRouteRegistry)[keyof typeof menuRouteRegistry]['to']

export function getMenuRoute(code: string): { to: MenuRoute } | undefined {
  return menuRouteRegistry[code as keyof typeof menuRouteRegistry]
}

const warnedNavigationIssues = new Set<string>()

function warnOnce(key: string, message: string) {
  if (!import.meta.env.DEV || warnedNavigationIssues.has(key)) return
  warnedNavigationIssues.add(key)
  // eslint-disable-next-line no-console
  console.warn(message)
}

export function getValidatedMenuRoute(
  menu: Pick<NavigationMenuItem, 'code' | 'path'>
): MenuRoute | null {
  if (!menu.path) return null

  const route = getMenuRoute(menu.code)
  if (!route) {
    warnOnce(
      `missing:${menu.code}`,
      `Navigation menu "${menu.code}" has no frontend route registry entry.`
    )
    return null
  }
  if (route.to !== menu.path) {
    warnOnce(
      `mismatch:${menu.code}:${menu.path}`,
      `Navigation menu "${menu.code}" path "${menu.path}" does not match frontend route "${route.to}".`
    )
    return null
  }
  return route.to
}

export function getFirstAvailableNavigationTarget(
  navigation: NavigationResponse
): MenuRoute | null {
  for (const group of navigation.groups) {
    for (const menu of group.menus) {
      const rootTarget = getValidatedMenuRoute(menu)
      if (rootTarget) return rootTarget

      for (const child of menu.children) {
        const childTarget = getValidatedMenuRoute(child)
        if (childTarget) return childTarget
      }
    }
  }
  return null
}

export function isNavigationPathAvailable(
  pathname: string,
  navigation: NavigationResponse
): boolean {
  for (const group of navigation.groups) {
    for (const menu of group.menus) {
      for (const candidate of [menu, ...menu.children]) {
        const target = getValidatedMenuRoute(candidate)
        if (
          target &&
          (pathname === target || pathname.startsWith(`${target}/`))
        ) {
          return true
        }
      }
    }
  }
  return false
}
