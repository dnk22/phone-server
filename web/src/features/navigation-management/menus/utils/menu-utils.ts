import { type MenuFilters } from '../schemas/menu-filters-schema'
import { type MenuFormValues } from '../schemas/menu-form-schema'
import {
  type CreateMenuRequest,
  type ListMenusParams,
  type MenuDetail,
  type MenuListItem,
  type MenuTableRow,
  type UpdateMenuRequest,
} from '../types/menu.types'

export const emptyMenuFormValues: MenuFormValues = {
  group_code: '',
  parent_id: '',
  product_code: '',
  feature_code: '',
  code: '',
  name: '',
  path: '',
  icon: '',
  sort_order: 0,
  is_visible: true,
  is_active: true,
}
export function menuToFormValues(menu: MenuDetail): MenuFormValues {
  return {
    group_code: menu.group_code ?? '',
    parent_id: menu.parent_id ?? '',
    product_code: menu.product_code ?? '',
    feature_code: menu.feature_code ?? '',
    code: menu.code,
    name: menu.name,
    path: menu.path ?? '',
    icon: menu.icon ?? '',
    sort_order: menu.sort_order,
    is_visible: menu.is_visible,
    is_active: menu.is_active,
  }
}

function nullable(value: string) {
  return value.trim() || null
}
export function formValuesToCreateMenu(
  values: MenuFormValues
): CreateMenuRequest {
  return {
    group_code: nullable(values.group_code),
    parent_id: nullable(values.parent_id),
    product_code: nullable(values.product_code),
    feature_code: nullable(values.feature_code),
    code: values.code.trim().toLowerCase(),
    name: values.name.trim(),
    path: nullable(values.path),
    icon: nullable(values.icon),
    sort_order: values.sort_order,
    is_visible: values.is_visible,
    is_active: values.is_active,
  }
}
function editable(values: MenuFormValues) {
  const { code: _, ...rest } = formValuesToCreateMenu(values)
  return rest
}
export function getMenuChanges(
  initial: MenuFormValues,
  current: MenuFormValues
): UpdateMenuRequest {
  const before = editable(initial)
  const after = editable(current)
  return Object.fromEntries(
    Object.entries(after).filter(
      ([key, value]) => value !== before[key as keyof typeof before]
    )
  ) as UpdateMenuRequest
}
export function toListMenusParams(filters: MenuFilters): ListMenusParams {
  return {
    page: filters.page,
    page_size: filters.page_size,
    search: filters.search?.trim() || undefined,
    group_code: filters.group_code,
    product_code: filters.product_code,
    is_active: filters.is_active,
    is_visible: filters.is_visible,
    sort_by: filters.sort_by,
    sort_order: filters.sort_order,
  }
}

export function groupMenusForTable(items: MenuListItem[]): MenuTableRow[] {
  const groups = new Map<
    string,
    { code: string | null; name: string; items: MenuListItem[] }
  >()
  for (const menu of items) {
    const key = menu.group_code ?? '__ungrouped__'
    const group = groups.get(key)
    if (group) group.items.push(menu)
    else
      groups.set(key, {
        code: menu.group_code,
        name: menu.group_name ?? 'Không thuộc nhóm',
        items: [menu],
      })
  }
  const rows: MenuTableRow[] = []
  for (const [key, group] of groups) {
    rows.push({
      kind: 'group',
      id: `group-${key}`,
      groupName: group.name,
      groupCode: group.code,
    })
    const ids = new Set(group.items.map((menu) => menu.id))
    const children = new Map<string, MenuListItem[]>()
    for (const menu of group.items)
      if (menu.parent_id && ids.has(menu.parent_id))
        children.set(menu.parent_id, [
          ...(children.get(menu.parent_id) ?? []),
          menu,
        ])
    const rendered = new Set<string>()
    for (const menu of group.items.filter(
      (item) => !item.parent_id || !ids.has(item.parent_id)
    )) {
      rows.push({
        kind: 'menu',
        id: menu.id,
        menu,
        depth: menu.parent_id ? 1 : 0,
      })
      rendered.add(menu.id)
      for (const child of children.get(menu.id) ?? []) {
        rows.push({ kind: 'menu', id: child.id, menu: child, depth: 1 })
        rendered.add(child.id)
      }
    }
    for (const menu of group.items)
      if (!rendered.has(menu.id))
        rows.push({ kind: 'menu', id: menu.id, menu, depth: 1 })
  }
  return rows
}
export function formatMenuDate(value: string) {
  return new Intl.DateTimeFormat('vi-VN', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}
