import { createFileRoute } from '@tanstack/react-router'
import { MenuEditPage } from '@/features/menus/pages/menu-edit-page'

export const Route = createFileRoute(
  '/_authenticated/admin/menus/$menuId/edit'
)({ component: MenuEditPage })
