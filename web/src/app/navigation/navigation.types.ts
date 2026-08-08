export type NavigationMenuItem = {
  code: string
  name: string
  path: string | null
  icon: string | null
  feature_code: string | null
  children: NavigationMenuItem[]
}

export type NavigationMenuGroup = {
  group_code: string | null
  group_name: string | null
  menus: NavigationMenuItem[]
}

export type NavigationResponse = {
  feature_codes: string[]
  groups: NavigationMenuGroup[]
}
