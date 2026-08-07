import { type PermissionFilters } from '../schemas/permission-filters-schema'
import { type PermissionFormValues } from '../schemas/permission-form-schema'
import {
  type ListPermissionsParams,
  type Permission,
  type UpdatePermissionPayload,
} from '../types/permission.types'

export function toListPermissionsParams(
  search: PermissionFilters
): ListPermissionsParams {
  return {
    page: search.page,
    page_size: search.page_size,
    search: search.search?.trim() || undefined,
    product_id: search.product_id,
    is_active: search.is_active,
  }
}

export function permissionToFormValues(
  permission: Permission
): PermissionFormValues {
  return {
    name: permission.name,
    description: permission.description ?? '',
    product_id: permission.product_id,
    is_active: permission.is_active,
  }
}

export function formValuesToUpdatePermission(
  values: PermissionFormValues
): UpdatePermissionPayload {
  return {
    name: values.name.trim(),
    description: values.description.trim() || null,
    product_id: values.product_id,
    is_active: values.is_active,
  }
}

export function formatPermissionDate(value: string | null | undefined) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '—'

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

export function formatPermissionValue(value: string | null | undefined) {
  return value?.trim() || '—'
}
