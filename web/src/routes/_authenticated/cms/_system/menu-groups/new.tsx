import { createFileRoute } from '@tanstack/react-router'
import { MenuGroupCreatePage } from '@/features/navigation-management/menu-groups/pages/menu-group-create-page'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/menu-groups/new'
)({
  component: MenuGroupCreatePage,
})
