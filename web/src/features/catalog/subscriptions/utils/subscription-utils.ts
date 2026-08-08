import { type SubscriptionFilters } from '../schemas/subscription-filters-schema'
import {
  type ListSubscriptionUsersParams,
  type SubscriptionStatus,
} from '../types/subscription.types'

export function toListSubscriptionUsersParams(
  search: SubscriptionFilters
): ListSubscriptionUsersParams {
  return {
    page: search.page,
    page_size: search.page_size,
    search: search.search || undefined,
    sort_by: search.sort_by,
    sort_order: search.sort_order,
  }
}

export function formatSubscriptionDate(value: string | null) {
  if (!value) return 'Không giới hạn'
  return new Intl.DateTimeFormat('vi-VN', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

const statusLabels: Record<SubscriptionStatus, string> = {
  pending: 'Đang chờ',
  active: 'Hoạt động',
  expired: 'Hết hạn',
  cancelled: 'Đã hủy',
  suspended: 'Tạm ngưng',
}

export function getSubscriptionStatusLabel(status: SubscriptionStatus) {
  return statusLabels[status]
}
