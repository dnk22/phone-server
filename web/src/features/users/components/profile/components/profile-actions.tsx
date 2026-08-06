import { ArrowLeft, Loader2, Pencil, UserCheck, UserX } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { type UserDetail } from '../../../api/users.types'

type ProfileActionsProps = {
  user?: UserDetail
  isStatusPending?: boolean
  isSelf?: boolean
  onBack?: () => void
  onEdit?: () => void
  onToggleStatus?: () => void
}

export function ProfileActions({
  user,
  isStatusPending = false,
  isSelf = false,
  onBack,
  onEdit,
  onToggleStatus,
}: ProfileActionsProps) {
  return (
    <div className='flex gap-2'>
      <Button variant='outline' className='space-x-1' onClick={onBack}>
        <span>Back</span> <ArrowLeft size={18} />
      </Button>
      <Button className='space-x-1' onClick={onEdit}>
        <span>Edit User</span> <Pencil size={18} />
      </Button>
      {user ? (
        <Button
          variant={user.is_active ? 'destructive' : 'outline'}
          className='space-x-1'
          disabled={isStatusPending || (isSelf && user.is_active)}
          onClick={onToggleStatus}
        >
          {isStatusPending ? (
            <Loader2 className='animate-spin' />
          ) : user.is_active ? (
            <UserX size={18} />
          ) : (
            <UserCheck size={18} />
          )}
          <span>{user.is_active ? 'Deactivate' : 'Activate'}</span>
        </Button>
      ) : null}
    </div>
  )
}
