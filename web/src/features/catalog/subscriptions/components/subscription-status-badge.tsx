import { Badge } from '@/components/ui/badge'
import { type SubscriptionStatus } from '../types/subscription.types'
import { getSubscriptionStatusLabel } from '../utils/subscription-utils'

export function SubscriptionStatusBadge({
  status,
}: {
  status: SubscriptionStatus
}) {
  return (
    <Badge
      variant={
        status === 'active'
          ? 'default'
          : status === 'cancelled' || status === 'expired'
            ? 'secondary'
            : 'outline'
      }
    >
      {getSubscriptionStatusLabel(status)}
    </Badge>
  )
}
