import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import { type UserDetail } from '../../../api/users.types'
import { callTypes } from '../../../data/data'
import { getUserStatus } from '../../../utils/user-formatters'

type UserStatusBadgeProps = {
  user: Pick<UserDetail, 'is_active'>
}

export function UserStatusBadge({ user }: UserStatusBadgeProps) {
  const status = getUserStatus(user)

  return (
    <Badge variant='outline' className={cn('capitalize', callTypes.get(status))}>
      {status}
    </Badge>
  )
}
