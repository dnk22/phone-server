import { type FeatureFilters } from '../schemas/feature-filters-schema'
import { type FeatureFormValues } from '../schemas/feature-form-schema'
import {
  type Feature,
  type FeaturePermission,
  type ListFeaturesParams,
  type PermissionMetadataUpdate,
  type UpdateFeatureRequest,
} from '../types/feature.types'

export function toListFeaturesParams(
  filters: FeatureFilters
): ListFeaturesParams {
  return {
    page: filters.page,
    page_size: filters.page_size,
    search: filters.search?.trim() || undefined,
    product_code: filters.product_code,
    is_active: filters.is_active,
    sort_by: filters.sort_by,
    sort_order: filters.sort_order,
  }
}

export function featureToFormValues(
  feature: Feature,
  permissions: FeaturePermission[]
): FeatureFormValues {
  return {
    name: feature.name,
    description: feature.description ?? '',
    is_active: feature.is_active,
    permissions: permissions.map((permission) => ({
      ...permission,
      description: permission.description ?? '',
    })),
  }
}

export function getFeatureChanges(
  initial: FeatureFormValues,
  current: FeatureFormValues
): UpdateFeatureRequest {
  const payload: UpdateFeatureRequest = {}
  if (current.name.trim() !== initial.name.trim()) {
    payload.name = current.name.trim()
  }
  const initialDescription = initial.description.trim() || null
  const currentDescription = current.description.trim() || null
  if (currentDescription !== initialDescription) {
    payload.description = currentDescription
  }
  if (current.is_active !== initial.is_active) {
    payload.is_active = current.is_active
  }

  const initialByCode = new Map(
    initial.permissions.map((permission) => [permission.code, permission])
  )
  const permissionChanges: PermissionMetadataUpdate[] = []
  for (const permission of current.permissions) {
    const before = initialByCode.get(permission.code)
    if (!before) continue
    const changes: PermissionMetadataUpdate = { code: permission.code }
    if (permission.name.trim() !== before.name.trim()) {
      changes.name = permission.name.trim()
    }
    const beforeDescription = before.description.trim() || null
    const nextDescription = permission.description.trim() || null
    if (nextDescription !== beforeDescription) {
      changes.description = nextDescription
    }
    if (permission.is_active !== before.is_active) {
      changes.is_active = permission.is_active
    }
    if (Object.keys(changes).length > 1) permissionChanges.push(changes)
  }
  if (permissionChanges.length) payload.permissions = permissionChanges
  return payload
}

export function formatFeatureDate(value: string) {
  return new Intl.DateTimeFormat('vi-VN', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}
