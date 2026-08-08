import { useMemo } from 'react'
import {
  getMenuRoute,
  getNavigationIcon,
  useNavigationMenus,
  type NavigationMenuItem,
} from '@/app/navigation'
import { useAuthStore } from '@/features/auth'
import { type NavGroup, type NavItem, type NavLink } from '../types'

const warnedNavigationIssues = new Set<string>()

function warnOnce(key: string, message: string) {
  if (!import.meta.env.DEV || warnedNavigationIssues.has(key)) return
  warnedNavigationIssues.add(key)
  // eslint-disable-next-line no-console
  console.warn(message)
}

function toNavLink(menu: NavigationMenuItem): NavLink | null {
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
  }
  return {
    title: menu.name,
    url: route.to,
    icon: getNavigationIcon(menu.icon),
  }
}

function toNavItem(menu: NavigationMenuItem): NavItem | null {
  const children = menu.children
    .map(toNavLink)
    .filter((item): item is NavLink => item !== null)
  if (children.length) {
    return {
      title: menu.name,
      icon: getNavigationIcon(menu.icon),
      items: children,
    }
  }
  return toNavLink(menu)
}

export function useNavigationGroups() {
  const isAuthenticated = useAuthStore(
    (state) => state.status === 'authenticated'
  )
  const query = useNavigationMenus(isAuthenticated)
  const groups = useMemo<NavGroup[]>(
    () =>
      (query.data?.groups ?? [])
        .map((group) => ({
          title: group.group_name ?? '',
          items: group.menus
            .map(toNavItem)
            .filter((item): item is NavItem => item !== null),
        }))
        .filter((group) => group.items.length > 0),
    [query.data?.groups]
  )
  return { ...query, groups }
}
