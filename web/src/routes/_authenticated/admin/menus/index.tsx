import { createFileRoute } from '@tanstack/react-router'
import { MenuListPage } from '@/features/menus'
import { menuFiltersSchema } from '@/features/menus/schemas/menu-filters-schema'

export const Route = createFileRoute('/_authenticated/admin/menus/')({
  validateSearch: menuFiltersSchema,
  component: MenuListPage,
})
