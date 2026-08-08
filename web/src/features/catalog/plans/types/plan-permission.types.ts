import { type ResolvedPermission } from '@/features/catalog/permissions/types/permission.types'

export type FeaturePermissionGroup = {
  featureCode: string
  featureName: string
  permissions: ResolvedPermission[]
}
