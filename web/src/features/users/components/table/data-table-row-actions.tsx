import { DotsHorizontalIcon } from '@radix-ui/react-icons'
import { type Row } from '@tanstack/react-table'
import { useNavigate } from '@tanstack/react-router'
import { Eye, UserCheck, UserPen, UserX } from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuShortcut,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { handleServerError } from '@/lib/handle-server-error'
import { type UserListItem } from '../../api/users.types'
import { useToggleUserStatus } from '../../hooks/use-toggle-user-status'

type DataTableRowActionsProps = {
  row: Row<UserListItem>
}

export function DataTableRowActions({ row }: DataTableRowActionsProps) {
  const navigate = useNavigate()
  const toggleStatus = useToggleUserStatus()
  const user = row.original

  async function handleToggleStatus() {
    try {
      await toggleStatus.mutateAsync({
        userId: user.id,
        isActive: user.is_active,
      })
    } catch (error) {
      handleServerError(error)
    }
  }

  return (
    <>
      <DropdownMenu modal={false}>
        <DropdownMenuTrigger asChild>
          <Button
            variant='ghost'
            className='flex h-8 w-8 p-0 data-[state=open]:bg-muted'
          >
            <DotsHorizontalIcon className='h-4 w-4' />
            <span className='sr-only'>Open menu</span>
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align='end' className='w-40'>
          <DropdownMenuItem
            onClick={() =>
              navigate({
                to: '/admin/users/$userId',
                params: { userId: user.id },
              })
            }
          >
            View
            <DropdownMenuShortcut>
              <Eye size={16} />
            </DropdownMenuShortcut>
          </DropdownMenuItem>
          <DropdownMenuItem
            onClick={() =>
              navigate({
                to: '/admin/users/$userId/edit',
                params: { userId: user.id },
              })
            }
          >
            Edit
            <DropdownMenuShortcut>
              <UserPen size={16} />
            </DropdownMenuShortcut>
          </DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuItem
            onClick={handleToggleStatus}
            disabled={toggleStatus.isPending}
            className={user.is_active ? 'text-red-500!' : undefined}
          >
            {user.is_active ? 'Deactivate' : 'Activate'}
            <DropdownMenuShortcut>
              {user.is_active ? <UserX size={16} /> : <UserCheck size={16} />}
            </DropdownMenuShortcut>
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </>
  )
}
