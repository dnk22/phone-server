import { type ReactNode } from 'react'

type ProductPageHeaderProps = {
  title: string
  description: string
  actions?: ReactNode
}

export function ProductPageHeader({
  title,
  description,
  actions,
}: ProductPageHeaderProps) {
  return (
    <div className='flex flex-wrap items-end justify-between gap-2'>
      <div>
        <h2 className='text-2xl font-bold tracking-tight'>{title}</h2>
        <p className='text-muted-foreground'>{description}</p>
      </div>
      {actions}
    </div>
  )
}
