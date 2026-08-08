import { createFileRoute } from '@tanstack/react-router'
import { MenuRoutePage } from '@/features/navigation-management/menus/pages/menu-route-page'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/menus/$menuId'
)({
  component: MenuRoutePage,
})
