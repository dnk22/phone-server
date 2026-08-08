import { createFileRoute } from '@tanstack/react-router'
import { SubscriptionListPage } from '@/features/subscriptions'
import { subscriptionFiltersSchema } from '@/features/subscriptions/schemas/subscription-filters-schema'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/subscriptions/'
)({
  validateSearch: subscriptionFiltersSchema,
  component: SubscriptionListPage,
})
