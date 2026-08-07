import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui/badge'

export function PermissionStatusBadge({ active }: { active: boolean }) {
  return (
    <Badge
      variant='outline'
      className={cn(
        active
          ? 'border-teal-200 bg-teal-100/30 text-teal-900 dark:text-teal-200'
          : 'border-neutral-300 bg-neutral-300/40'
      )}
    >
      {active ? 'Đang hoạt động' : 'Ngừng hoạt động'}
    </Badge>
  )
}
