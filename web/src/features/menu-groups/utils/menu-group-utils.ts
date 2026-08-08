import { type MenuGroupFilters } from '../schemas/menu-group-filters-schema'
import { type MenuGroupFormValues } from '../schemas/menu-group-form-schema'
import {
  type ListMenuGroupsParams,
  type MenuGroup,
} from '../types/menu-group.types'

export const emptyMenuGroupFormValues: MenuGroupFormValues = {
  group_code: '',
  group_name: '',
}

export function menuGroupToFormValues(group: MenuGroup): MenuGroupFormValues {
  return { group_code: group.group_code, group_name: group.group_name }
}

export function toListMenuGroupsParams(
  filters: MenuGroupFilters
): ListMenuGroupsParams {
  return {
    page: filters.page,
    page_size: filters.page_size,
    search: filters.search?.trim() || undefined,
  }
}

export function formatMenuGroupDate(value: string) {
  return new Intl.DateTimeFormat('vi-VN', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}
