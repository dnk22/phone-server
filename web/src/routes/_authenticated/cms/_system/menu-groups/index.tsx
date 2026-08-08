import { createFileRoute } from '@tanstack/react-router'
import { MenuGroupListPage } from '@/features/menu-groups'
import { menuGroupFiltersSchema } from '@/features/menu-groups/schemas/menu-group-filters-schema'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/menu-groups/'
)({
  validateSearch: menuGroupFiltersSchema,
  component: MenuGroupListPage,
})
