import { createFileRoute } from '@tanstack/react-router'
import { MenuGroupListPage } from '@/features/navigation-management/menu-groups'
import { menuGroupFiltersSchema } from '@/features/navigation-management/menu-groups/schemas/menu-group-filters-schema'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/menu-groups/'
)({
  validateSearch: menuGroupFiltersSchema,
  staticData: { menuCode: 'admin.menu-groups' },
  component: MenuGroupListPage,
})
