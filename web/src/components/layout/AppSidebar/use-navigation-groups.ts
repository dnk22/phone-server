import { useMemo } from 'react'
import {
  filterNavigationGroups,
  getNavigationIcon,
  getValidatedMenuRoute,
  useNavigationMenus,
  type NavigationMenuItem,
} from '@/app/navigation'
import { useAuthStore } from '@/features/auth'
import { type NavGroup, type NavItem, type NavLink } from '../types'

function toNavLink(menu: NavigationMenuItem): NavLink | null {
  const target = getValidatedMenuRoute(menu)
  if (!target) return null
  return {
    title: menu.name,
    url: target,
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
  const groups = useMemo<NavGroup[]>(() => {
    const navigationGroups = filterNavigationGroups(query.data?.groups ?? [])
    return navigationGroups
      .map((group) => ({
        title: group.group_name ?? '',
        items: group.menus
          .map(toNavItem)
          .filter((item): item is NavItem => item !== null),
      }))
      .filter((group) => group.items.length > 0)
  }, [query.data?.groups])
  return { ...query, groups }
}
