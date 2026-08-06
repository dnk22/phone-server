import { useNavigate } from '@tanstack/react-router'
import { UserPlus } from 'lucide-react'
import { Button } from '@/components/ui/button'

export function UsersPrimaryButtons() {
  const navigate = useNavigate()

  return (
    <div className='flex gap-2'>
      <Button
        variant='outline'
        className='space-x-1'
        onClick={() => navigate({ to: '/admin/users/new' })}
      >
        <span>Add User</span> <UserPlus size={18} />
      </Button>
    </div>
  )
}
