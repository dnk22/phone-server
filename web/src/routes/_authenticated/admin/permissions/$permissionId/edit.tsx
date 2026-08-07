import { createFileRoute } from '@tanstack/react-router'
import { PermissionEditPage } from '@/features/permissions/pages/permission-edit-page'

export const Route = createFileRoute(
  '/_authenticated/admin/permissions/$permissionId/edit'
)({
  component: PermissionEditPage,
})
