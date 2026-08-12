import { createFileRoute } from '@tanstack/react-router'
import { MenuListPage } from '@/features/navigation-management/menus'
import { menuFiltersSchema } from '@/features/navigation-management/menus/schemas/menu-filters-schema'

export const Route = createFileRoute('/_authenticated/cms/_system/menus/')({
  validateSearch: menuFiltersSchema,
  staticData: { menuCode: 'admin.menus' },
  component: MenuListPage,
})
