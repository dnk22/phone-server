import { createFileRoute } from '@tanstack/react-router'
import { MenuGroupRoutePage } from '@/features/menu-groups/pages/menu-group-route-page'

export const Route = createFileRoute(
  '/_authenticated/admin/menu-groups/$groupCode'
)({ component: MenuGroupRoutePage })
