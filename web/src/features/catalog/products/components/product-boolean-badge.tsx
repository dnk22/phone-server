import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui/badge'

type ProductBooleanBadgeProps = {
  value: boolean
  enabledLabel: string
  disabledLabel: string
}

export function ProductBooleanBadge({
  value,
  enabledLabel,
  disabledLabel,
}: ProductBooleanBadgeProps) {
  return (
    <Badge
      variant='outline'
      className={cn(
        value
          ? 'border-teal-200 bg-teal-100/30 text-teal-900 dark:text-teal-200'
          : 'border-neutral-300 bg-neutral-300/40'
      )}
    >
      {value ? enabledLabel : disabledLabel}
    </Badge>
  )
}
