export type ResolvedPermission = {
  code: string
  name: string
  description: string | null
  is_active: boolean
  feature_code: string
  feature_name: string
}

export type ResolvePermissionsResponse = {
  items: ResolvedPermission[]
}
