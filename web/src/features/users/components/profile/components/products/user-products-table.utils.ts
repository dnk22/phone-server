import { type UserProductSubscription } from '../../../../api/users.types'
import {
  formatDateTime,
  formatEmptyValue,
} from '../../../../utils/user-formatters'

export function formatSubscriptionStatus(
  status: UserProductSubscription['status']
) {
  return status.replace(/_/g, ' ')
}

export function getSubscriptionProductName(
  subscription: UserProductSubscription
) {
  return formatEmptyValue(subscription.product_name)
}

export function getSubscriptionProductCode(
  subscription: UserProductSubscription
) {
  return formatEmptyValue(subscription.product_id)
}

export function getSubscriptionPlanName(subscription: UserProductSubscription) {
  return formatEmptyValue(subscription.plan_name)
}

export function formatSubscriptionDate(value: string | null | undefined) {
  return formatDateTime(value)
}
