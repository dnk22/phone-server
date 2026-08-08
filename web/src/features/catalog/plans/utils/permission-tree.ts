import { type ResolvedPermission } from '@/features/catalog/permissions/types/permission.types'
import { type FeaturePermissionGroup } from '../types/plan-permission.types'

export function groupPermissionsByFeature(
  permissions: ResolvedPermission[]
): FeaturePermissionGroup[] {
  const groups = new Map<string, FeaturePermissionGroup>()

  for (const permission of permissions) {
    const group = groups.get(permission.feature_code)
    if (group) {
      group.permissions.push(permission)
      continue
    }
    groups.set(permission.feature_code, {
      featureCode: permission.feature_code,
      featureName: permission.feature_name,
      permissions: [permission],
    })
  }

  return [...groups.values()]
}
