import { type InformationGroupProps } from '../../types/device-information.types'

export function InformationGroup({
  icon: Icon,
  label,
  children,
}: InformationGroupProps) {
  const labelId = `device-${label.toLowerCase()}-group`

  return (
    <section aria-labelledby={labelId}>
      <h3
        id={labelId}
        className='mb-2 flex items-center gap-1.5 text-[11px] font-semibold text-muted-foreground uppercase'
      >
        <Icon className='size-3.5' />
        {label}
      </h3>
      <div className='rounded-lg bg-muted/25 p-3 ring-1 ring-border/40'>
        {children}
      </div>
    </section>
  )
}
