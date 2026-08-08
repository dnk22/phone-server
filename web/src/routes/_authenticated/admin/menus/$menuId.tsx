import { createFileRoute } from '@tanstack/react-router'
import { MenuRoutePage } from '@/features/menus/pages/menu-route-page'

export const Route = createFileRoute('/_authenticated/admin/menus/$menuId')({
  component: MenuRoutePage,
})
