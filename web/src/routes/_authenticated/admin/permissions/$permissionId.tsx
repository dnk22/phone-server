import { createFileRoute } from '@tanstack/react-router'
import { PermissionRoutePage } from '@/features/permissions/pages/permission-route-page'

export const Route = createFileRoute(
  '/_authenticated/admin/permissions/$permissionId'
)({
  component: PermissionRoutePage,
})
