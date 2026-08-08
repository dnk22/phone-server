import { type LinkProps } from '@tanstack/react-router'

type MenuRouteDefinition = {
  to: LinkProps['to']
}

export const menuRouteRegistry = {
  dashboard: { to: '/' },
  apps: { to: '/apps' },
  tasks: { to: '/tasks' },
  chats: { to: '/chats' },
  users: { to: '/admin/users' },
  'admin.users': { to: '/admin/users' },
  'admin.products': { to: '/admin/products' },
  'admin.features': { to: '/admin/features' },
  'admin.plans': { to: '/admin/plans' },
  'admin.subscriptions': { to: '/admin/subscriptions' },
  'admin.menu-groups': { to: '/admin/menu-groups' },
  'admin.menus': { to: '/admin/menus' },
  settings: { to: '/settings' },
  'settings.account': { to: '/settings/account' },
  'settings.appearance': { to: '/settings/appearance' },
  'settings.notifications': { to: '/settings/notifications' },
  'settings.display': { to: '/settings/display' },
  'help-center': { to: '/help-center' },
} as const satisfies Record<string, MenuRouteDefinition>

export type MenuRoute =
  (typeof menuRouteRegistry)[keyof typeof menuRouteRegistry]['to']

export function getMenuRoute(code: string): { to: MenuRoute } | undefined {
  return menuRouteRegistry[code as keyof typeof menuRouteRegistry]
}
