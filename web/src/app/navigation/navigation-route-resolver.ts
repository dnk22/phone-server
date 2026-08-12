import { type AnyRoute } from '@tanstack/react-router'
import {
  type NavigationMenuGroup,
  type NavigationMenuItem,
  type NavigationResponse,
} from './navigation.types'

export type MenuRoute = string

let compiledMenuRoutes: ReadonlyMap<string, MenuRoute> | null = null
const warnedNavigationIssues = new Set<string>()

function isRoute(value: unknown): value is AnyRoute {
  return (
    typeof value === 'object' &&
    value !== null &&
    'options' in value &&
    'fullPath' in value
  )
}

function getRouteChildren(route: AnyRoute): AnyRoute[] {
  const children: unknown = route.children
  if (!children || typeof children !== 'object') return []
  return Object.values(children).filter(isRoute)
}

export function initializeNavigationRoutes(routeTree: AnyRoute): void {
  const routes = new Map<string, MenuRoute>()

  function visit(route: AnyRoute) {
    const menuCode = route.options.staticData?.menuCode?.trim()
    if (menuCode) {
      if (routes.has(menuCode)) {
        throw new Error(`Duplicate navigation menuCode: ${menuCode}`)
      }
      if (!route.to) {
        throw new Error(`Navigation route is not initialized: ${menuCode}`)
      }
      routes.set(menuCode, route.to)
    }
    getRouteChildren(route).forEach(visit)
  }

  visit(routeTree)
  compiledMenuRoutes = routes
}

function getCompiledMenuRoutes(): ReadonlyMap<string, MenuRoute> {
  if (!compiledMenuRoutes) {
    throw new Error('Navigation routes have not been initialized.')
  }
  return compiledMenuRoutes
}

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

  const routePath = getCompiledMenuRoutes().get(menu.code)
  if (!routePath) {
    warnOnce(
      `missing:${menu.code}`,
      `Navigation menu dropped: route not registered; code=${menu.code}; path=${menu.path}`
    )
    return null
  }
  if (routePath !== menu.path) {
    warnOnce(
      `mismatch:${menu.code}:${menu.path}`,
      `Navigation menu path mismatch; code=${menu.code}; backendPath=${menu.path}; routePath=${routePath}`
    )
    return null
  }
  return routePath
}

export function filterNavigationMenu(
  menu: NavigationMenuItem
): NavigationMenuItem | null {
  const children = menu.children
    .map(filterNavigationMenu)
    .filter((item): item is NavigationMenuItem => item !== null)

  if (!menu.path) {
    return children.length ? { ...menu, children } : null
  }
  if (!getValidatedMenuRoute(menu)) return null
  return { ...menu, children }
}

export function filterNavigationGroups(
  groups: NavigationMenuGroup[]
): NavigationMenuGroup[] {
  return groups
    .map((group) => ({
      ...group,
      menus: group.menus
        .map(filterNavigationMenu)
        .filter((menu): menu is NavigationMenuItem => menu !== null),
    }))
    .filter((group) => group.menus.length > 0)
}

function findFirstRoute(menus: NavigationMenuItem[]): MenuRoute | null {
  for (const menu of menus) {
    const route = getValidatedMenuRoute(menu)
    if (route) return route
    const childRoute = findFirstRoute(menu.children)
    if (childRoute) return childRoute
  }
  return null
}

export function getFirstAvailableNavigationTarget(
  navigation: NavigationResponse
): MenuRoute | null {
  for (const group of filterNavigationGroups(navigation.groups)) {
    const route = findFirstRoute(group.menus)
    if (route) return route
  }
  return null
}

function containsNavigationPath(
  pathname: string,
  menus: NavigationMenuItem[]
): boolean {
  for (const menu of menus) {
    const route = getValidatedMenuRoute(menu)
    if (route && (pathname === route || pathname.startsWith(`${route}/`))) {
      return true
    }
    if (containsNavigationPath(pathname, menu.children)) return true
  }
  return false
}

export function isNavigationPathAvailable(
  pathname: string,
  navigation: NavigationResponse
): boolean {
  return filterNavigationGroups(navigation.groups).some((group) =>
    containsNavigationPath(pathname, group.menus)
  )
}
