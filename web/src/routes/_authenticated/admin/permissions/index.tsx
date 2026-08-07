import { createFileRoute } from '@tanstack/react-router'
import { PermissionListPage } from '@/features/permissions'
import { permissionFiltersSchema } from '@/features/permissions/schemas/permission-filters-schema'

export const Route = createFileRoute('/_authenticated/admin/permissions/')({
  validateSearch: permissionFiltersSchema,
  component: PermissionListPage,
})
