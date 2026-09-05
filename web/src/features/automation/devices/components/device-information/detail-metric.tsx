import { type DetailMetricProps } from '../../types/device-information.types'

export function DetailMetric({ icon: Icon, label, value }: DetailMetricProps) {
  return (
    <div className='flex min-h-14 min-w-0 gap-2.5 items-center rounded-md bg-background/70 px-3 py-2.5'>
      <Icon className='size-4 shrink-0 text-muted-foreground' />
      <div className='flex min-w-0 flex-col justify-between items-start'>
        <dt className='text-[10px] font-medium text-muted-foreground'>
          {label}
        </dt>
        <dd className='text-xs font-semibold break-words'>{value}</dd>
      </div>
    </div>
  )
}
