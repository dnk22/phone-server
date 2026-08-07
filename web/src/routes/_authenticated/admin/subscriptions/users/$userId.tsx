import { createFileRoute } from '@tanstack/react-router'
import { SubscriptionUserDetailPage } from '@/features/subscriptions'

export const Route = createFileRoute(
  '/_authenticated/admin/subscriptions/users/$userId'
)({ component: SubscriptionUserDetailPage })
