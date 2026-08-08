import { createFileRoute } from '@tanstack/react-router'
import { MenuCreatePage } from '@/features/menus/pages/menu-create-page'

export const Route = createFileRoute('/_authenticated/cms/_system/menus/new')({
  component: MenuCreatePage,
})
