import { createFileRoute } from '@tanstack/react-router'
import { MenuEditPage } from '@/features/navigation-management/menus/pages/menu-edit-page'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/menus/$menuId/edit'
)({ component: MenuEditPage })
