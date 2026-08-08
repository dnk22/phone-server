import { createFileRoute } from '@tanstack/react-router'
import { SubscriptionUserDetailPage } from '@/features/catalog/subscriptions'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/subscriptions/users/$userId'
)({ component: SubscriptionUserDetailPage })
