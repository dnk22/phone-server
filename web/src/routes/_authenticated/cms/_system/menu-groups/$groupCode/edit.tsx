import { createFileRoute } from '@tanstack/react-router'
import { MenuGroupEditPage } from '@/features/navigation-management/menu-groups/pages/menu-group-edit-page'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/menu-groups/$groupCode/edit'
)({ component: MenuGroupEditPage })
