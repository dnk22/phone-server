import { cn } from '@/lib/utils'
import { type HealthStatProps } from '../../types/device-information.types'

export function HealthStat({
  icon: Icon,
  label,
  value,
  detail,
  featured = false,
}: HealthStatProps) {
  return (
    <div className='flex min-h-[6.25rem] min-w-0 flex-col items-center justify-evenly rounded-md bg-background/70 px-2 py-3 text-center'>
      <span className='flex items-center gap-1 text-[10px] font-semibold text-muted-foreground'>
        <Icon className='size-3' />
        {label}
      </span>
      <strong
        className={cn(
          'mt-1 text-lg leading-6 font-semibold break-words',
          featured && 'text-emerald-500 dark:text-emerald-400'
        )}
      >
        {value}
      </strong>
      <span className='mt-0.5 text-[10px] leading-4 break-words text-muted-foreground'>
        {detail}
      </span>
    </div>
  )
}
