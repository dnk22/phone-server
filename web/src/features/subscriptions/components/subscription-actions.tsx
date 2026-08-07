import { useState } from 'react'
import { DotsHorizontalIcon } from '@radix-ui/react-icons'
import { Ban, Pause, Play } from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuShortcut,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { ConfirmDialog } from '@/components/confirm-dialog'
import {
  useCancelSubscription,
  useResumeSubscription,
  useSuspendSubscription,
} from '../hooks/use-subscription-lifecycle'
import { type UserSubscription } from '../types/subscription.types'

type ConfirmAction = 'cancel' | 'suspend' | null

export function SubscriptionActions({
  subscription,
  userId,
}: {
  subscription: UserSubscription
  userId: string
}) {
  const [confirmAction, setConfirmAction] = useState<ConfirmAction>(null)
  const cancel = useCancelSubscription(userId)
  const suspend = useSuspendSubscription(userId)
  const resume = useResumeSubscription(userId)
  const isPending = cancel.isPending || suspend.isPending || resume.isPending
  const canCancel =
    subscription.status === 'pending' ||
    subscription.status === 'active' ||
    subscription.status === 'suspended'
  const canSuspend = subscription.status === 'active'
  const canResume = subscription.status === 'suspended'
  if (!canCancel && !canSuspend && !canResume)
    return (
      <span className='text-sm text-muted-foreground'>Không có thao tác</span>
    )

  const confirm = async () => {
    try {
      if (confirmAction === 'cancel') await cancel.mutateAsync(subscription.id)
      if (confirmAction === 'suspend')
        await suspend.mutateAsync(subscription.id)
      setConfirmAction(null)
    } catch {
      // The mutation owns the backend error toast; keep the dialog open for retry.
    }
  }
  return (
    <>
      <DropdownMenu modal={false}>
        <DropdownMenuTrigger asChild>
          <Button variant='ghost' className='h-8 w-8 p-0' disabled={isPending}>
            <DotsHorizontalIcon />
            <span className='sr-only'>Mở menu</span>
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align='end' className='w-44'>
          {canResume ? (
            <DropdownMenuItem
              disabled={isPending}
              onClick={() => resume.mutate(subscription.id)}
            >
              Tiếp tục
              <DropdownMenuShortcut>
                <Play size={16} />
              </DropdownMenuShortcut>
            </DropdownMenuItem>
          ) : null}
          {canSuspend ? (
            <DropdownMenuItem
              disabled={isPending}
              onClick={() => setConfirmAction('suspend')}
            >
              Tạm ngưng
              <DropdownMenuShortcut>
                <Pause size={16} />
              </DropdownMenuShortcut>
            </DropdownMenuItem>
          ) : null}
          {canCancel ? (
            <DropdownMenuItem
              disabled={isPending}
              className='text-destructive focus:text-destructive'
              onClick={() => setConfirmAction('cancel')}
            >
              Hủy subscription
              <DropdownMenuShortcut>
                <Ban size={16} />
              </DropdownMenuShortcut>
            </DropdownMenuItem>
          ) : null}
        </DropdownMenuContent>
      </DropdownMenu>
      <ConfirmDialog
        open={confirmAction !== null}
        onOpenChange={(open) => {
          if (!open) setConfirmAction(null)
        }}
        title={
          confirmAction === 'cancel'
            ? 'Hủy subscription?'
            : 'Tạm ngưng subscription?'
        }
        desc={
          confirmAction === 'cancel'
            ? 'Subscription sẽ bị hủy và không thể tiếp tục lại.'
            : 'Subscription sẽ ngừng hiệu lực cho đến khi được tiếp tục.'
        }
        confirmText={
          confirmAction === 'cancel' ? 'Hủy subscription' : 'Tạm ngưng'
        }
        destructive={confirmAction === 'cancel'}
        isLoading={isPending}
        handleConfirm={() => void confirm()}
      />
    </>
  )
}
