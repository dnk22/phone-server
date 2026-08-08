import { type ProfileHeaderProps } from '../types/user-profile.types'

export function ProfileHeader({
  title,
  description,
  actions,
}: ProfileHeaderProps) {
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
