import { cn } from '@/lib/utils'
import { percentLabel, RESOURCE_WARNING } from '../presentation'

export function ResourceMeter({
  label,
  value,
  warn = true,
  className,
}: {
  label: string
  value: number | null
  warn?: boolean
  className?: string
}) {
  const warning = warn && value !== null && value >= RESOURCE_WARNING
  return (
    <div className={cn('min-w-0 space-y-1.5', className)}>
      <div className='flex flex-wrap items-baseline justify-between gap-x-2 text-xs'>
        <span className='text-muted-foreground'>{label}</span>
        <span className={cn('font-medium tabular-nums', warning && 'text-amber-700 dark:text-amber-400')}>
          {percentLabel(value)}
        </span>
      </div>
      {value !== null ? (
        <div
          role='progressbar'
          aria-label={label}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={value}
          className='h-1.5 overflow-hidden rounded-full bg-muted'
        >
          <div
            className={cn('h-full rounded-full', warning ? 'bg-amber-500' : 'bg-emerald-500')}
            style={{ width: value + '%' }}
          />
        </div>
      ) : (
        <div aria-hidden='true' className='h-1.5 rounded-full bg-muted' />
      )}
    </div>
  )
}
