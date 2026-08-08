import { createFileRoute } from '@tanstack/react-router'
import { SubscriptionListPage } from '@/features/catalog/subscriptions'
import { subscriptionFiltersSchema } from '@/features/catalog/subscriptions/schemas/subscription-filters-schema'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/subscriptions/'
)({
  validateSearch: subscriptionFiltersSchema,
  component: SubscriptionListPage,
})
