import { createFileRoute } from '@tanstack/react-router'
import { MenuGroupEditPage } from '@/features/menu-groups/pages/menu-group-edit-page'

export const Route = createFileRoute(
  '/_authenticated/admin/menu-groups/$groupCode/edit'
)({ component: MenuGroupEditPage })
