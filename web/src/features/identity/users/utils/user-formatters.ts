import { type UserListItem } from '../api/users.types'

export function getUserDisplayName(user: Pick<UserListItem, 'email' | 'full_name' | 'username'>) {
  return user.full_name || user.username || user.email
}

export function getUserStatus(user: Pick<UserListItem, 'is_active'>) {
  return user.is_active ? 'active' : 'inactive'
}

export function formatEmptyValue(value: string | null | undefined) {
  return value?.trim() || '—'
}

export function formatDateTime(value: string | null | undefined) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '—'

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}
