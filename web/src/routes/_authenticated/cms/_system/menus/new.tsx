import { createFileRoute } from '@tanstack/react-router'
import { MenuCreatePage } from '@/features/navigation-management/menus/pages/menu-create-page'

export const Route = createFileRoute('/_authenticated/cms/_system/menus/new')({
  component: MenuCreatePage,
})
