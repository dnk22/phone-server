import { createFileRoute } from '@tanstack/react-router'
import { MenuGroupRoutePage } from '@/features/navigation-management/menu-groups/pages/menu-group-route-page'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/menu-groups/$groupCode'
)({ component: MenuGroupRoutePage })
