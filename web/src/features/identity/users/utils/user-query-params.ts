import {
  type ListUsersParams,
} from '../api/users.types'
import { type UsersSearch } from '../schemas/user-filters.schema'

export function toListUsersParams(search: UsersSearch): ListUsersParams {
  return {
    page: search.page ?? 1,
    page_size: search.page_size ?? 20,
    search: search.search || undefined,
    is_active: search.is_active,
    role_code: search.role_code || undefined,
    sort_by: search.sort_by,
    sort_order: search.sort_order ?? 'desc',
  }
}
