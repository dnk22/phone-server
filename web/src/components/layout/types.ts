import { type MenuRoute } from '@/app/navigation'

type BaseNavItem = {
  title: string
  badge?: string
  icon?: React.ElementType
}

type NavLink = BaseNavItem & {
  url: MenuRoute
  items?: never
}

type NavCollapsible = BaseNavItem & {
  items: (BaseNavItem & { url: MenuRoute })[]
  url?: never
}

type NavItem = NavCollapsible | NavLink

type NavGroup = {
  title: string
  items: NavItem[]
}

export type { NavGroup, NavItem, NavCollapsible, NavLink }
