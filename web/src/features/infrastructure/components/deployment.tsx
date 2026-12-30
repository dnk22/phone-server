import { useEffect, useRef, useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { apiClient } from '@/services/api/api-client'
import {
  Circle,
  CircleCheck,
  CirclePause,
  CircleStop,
  CircleX,
  LoaderCircle,
  SkipForward,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { endpoint, type Node } from '../nodes'

const labels = [
  'Termux Runtime & Boot',
  'Core Packages',
  'Device Agent & Config',
  'Secure Enrollment',
]
const icons = {
  pending: Circle,
  running: LoaderCircle,
  waiting_for_user: CirclePause,
  completed: CircleCheck,
  failed: CircleX,
  skipped: SkipForward,
  canceled: CircleStop,
}
type Job = {
  id: string
  state: string
  operation: string
  version: number
  step: number
  active: boolean
  cancel: boolean
  groups: (keyof typeof icons | 'canceled')[]
  logs: { at: string; level: string; step: number; message: string }[]
}
function Terminal({ text }: { text: string }) {
  const ref = useRef<HTMLPreElement>(null)
  const follow = useRef(true)
  const [copied, setCopied] = useState('')
  useEffect(() => {
    if (ref.current && follow.current)
      ref.current.scrollTop = ref.current.scrollHeight
  }, [text])
  return (
    <div className='rounded-md bg-zinc-950 p-3 text-zinc-100'>
      <div className='flex items-center justify-between text-sm'>
        Deployment logs
        <Button
          variant='ghost'
          size='sm'
          disabled={!text}
          onClick={() =>
            void navigator.clipboard.writeText(text).then(
              () => setCopied('Copied'),
              () => setCopied('Copy failed')
            )
          }
        >
          {copied || 'Copy logs'}
        </Button>
      </div>
      <pre
        ref={ref}
        onScroll={(e) => {
          const el = e.currentTarget
          follow.current = el.scrollHeight - el.scrollTop - el.clientHeight < 8
        }}
        className='h-40 overflow-y-auto text-xs leading-5 break-all whitespace-pre-wrap'
      >
        {text || 'Waiting for start'}
      </pre>
    </div>
  )
}

export function Deployment({
  node,
  admin,
  onPause,
  onBusy,
}: {
  node: Node
  admin: boolean
  onPause?: () => void
  onBusy?: (busy: boolean) => void
}) {
  const [open, setOpen] = useState(false)
  const [confirm, setConfirm] = useState('')
  const [recovery, setRecovery] = useState(false)
  const url = endpoint + '/' + node.device_id + '/deployment'
  const query = useQuery({
    queryKey: ['deployment', url],
    queryFn: async () => (await apiClient.get<Job | null>(url)).data,
    refetchInterval: (q) => (q.state.data?.active ? 2000 : 5000),
    retry: 1,
  })
  const job = query.data
  const busy = open || !!job?.active
  useEffect(() => {
    if (busy) onPause?.()
    onBusy?.(busy)
    return () => onBusy?.(false)
  }, [busy, onBusy, onPause])
  const action = useMutation({
    mutationFn: async (op: string) => {
      const resume = op === 'continue' || op === 'cancel'
      return apiClient.post(
        resume ? url + '/' + job?.id : url,
        resume
          ? { action: op, version: job?.version, step: job?.step }
          : { operation: op, confirm, recovery_verified: recovery }
      )
    },
    onSettled: () => query.refetch(),
  })
  const managed = node.enrollment === 'enrolled'
  const unavailable =
    !node.usb_seen ||
    !!node.revoked_at ||
    query.isError ||
    query.isPending ||
    action.isPending
  const title = job?.active
    ? 'View deployment'
    : managed
      ? 'Manage Agent'
      : 'Deploy'
  const resolved =
    job?.groups.filter((x) => x === 'completed' || x === 'skipped').length ?? 0
  const logs =
    job?.logs
      .map(
        (e) =>
          new Date(e.at).toLocaleTimeString() +
          ' [' +
          e.level +
          ' · ' +
          (e.step + 1) +
          '] ' +
          e.message
      )
      .join('\n') ?? ''
  return (
    <Dialog
      open={open}
      onOpenChange={(value) => {
        if (value) onPause?.()
        setOpen(value)
      }}
    >
      <DialogTrigger asChild>
        <Button
          size='sm'
          disabled={!job?.active && (!node.usb_seen || !!node.revoked_at)}
        >
          {title}
        </Button>
      </DialogTrigger>
      <DialogContent className='max-h-[90dvh] min-w-0 gap-4 overflow-y-auto sm:max-w-2xl'>
        <DialogTitle>
          {title} · {node.name}
        </DialogTitle>
        <DialogDescription className='break-all'>
          {node.device_id} · Android{' '}
          {node.snapshot?.device.android_version ?? 'unknown'} ·{' '}
          {node.usb_seen ? 'USB' : 'USB required'} ·{' '}
          {node.snapshot?.device.version ?? 'Version unavailable'}
        </DialogDescription>
        <div className='flex flex-wrap justify-between gap-2 text-sm font-medium'>
          <span>Full Device Agent · {job?.operation ?? 'install'}</span>
          <span>
            {job?.state.replace(/_/g, ' ') ?? 'Ready'} · {resolved}/4
          </span>
        </div>
        <div className='grid gap-2 sm:grid-cols-2'>
          {labels.map((label, i) => {
            const status = job?.groups[i] ?? 'pending'
            const Icon = icons[status]
            return (
              <div
                key={label}
                aria-current={status === 'running' ? 'step' : undefined}
                className={
                  'flex items-center gap-3 rounded-lg border p-3 text-sm ' +
                  (status === 'running'
                    ? 'border-primary bg-primary/5'
                    : status === 'failed'
                      ? 'border-destructive/50'
                      : status === 'waiting_for_user'
                        ? 'border-amber-500/50'
                        : '')
                }
              >
                <Icon
                  className={
                    status === 'running'
                      ? 'animate-spin text-primary'
                      : status === 'completed'
                        ? 'text-emerald-600'
                        : status === 'waiting_for_user'
                          ? 'text-amber-500'
                          : status === 'failed'
                            ? 'text-destructive'
                            : 'text-muted-foreground'
                  }
                />
                <div>
                  {label}
                  <p className='text-xs text-muted-foreground'>
                    {status.replace(/_/g, ' ')}
                  </p>
                </div>
              </div>
            )
          })}
        </div>
        {job?.active && job.state !== 'running' && (
          <p
            role='status'
            className='rounded-md border border-amber-500 p-3 text-sm break-all whitespace-pre-wrap'
          >
            {job.logs[job.logs.length - 1]?.message}
          </p>
        )}
        <Terminal text={logs} />
        {(query.isError || action.isError) && (
          <p role='alert'>
            Request not confirmed. Check permissions, USB and the current job.{' '}
            <Button variant='link' onClick={() => void query.refetch()}>
              Refresh
            </Button>
          </p>
        )}
        {!job?.active && managed && admin && (
          <details>
            <summary>Uninstall Agent</summary>
            <p className='text-xs'>
              Retain SSH and Termux. Revoke Agent access. Type the device ID to
              confirm.
            </p>
            <Input
              aria-label='Confirm device ID'
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
            />
            <label>
              <input
                type='checkbox'
                checked={recovery}
                onChange={(e) => setRecovery(e.target.checked)}
              />{' '}
              Owner approved and SSH recovery verified
            </label>
            <Button
              variant='destructive'
              disabled={unavailable || !recovery || confirm !== node.device_id}
              onClick={() => action.mutate('uninstall')}
            >
              Uninstall
            </Button>
          </details>
        )}
        <div className='flex flex-wrap justify-end gap-2'>
          {job?.active ? (
            <>
              <Button
                variant='outline'
                disabled={
                  job.cancel ||
                  action.isPending ||
                  (job.operation === 'uninstall' && job.step >= 2)
                }
                onClick={() => action.mutate('cancel')}
              >
                {job.cancel ? 'Cancel requested' : 'Cancel'}
              </Button>
              {job.state !== 'running' && (
                <Button
                  disabled={unavailable}
                  onClick={() => action.mutate('continue')}
                >
                  {job.state === 'failed' ? 'Retry' : 'Continue'}
                </Button>
              )}
            </>
          ) : job &&
            (job.state === 'failed' || job.state === 'canceled') &&
            job.operation !== 'uninstall' ? (
            <Button
              disabled={!node.usb_seen || !!node.revoked_at || action.isPending}
              onClick={() => action.mutate(job.operation)}
            >
              Retry {job.operation}
            </Button>
          ) : managed ? (
            ['update', 'repair', 'rollback'].map((op) => (
              <Button
                key={op}
                disabled={unavailable}
                className='capitalize'
                onClick={() => action.mutate(op)}
              >
                {op}
              </Button>
            ))
          ) : (
            <Button
              disabled={unavailable}
              onClick={() => action.mutate('install')}
            >
              Start installation
            </Button>
          )}
          <Button variant='secondary' onClick={() => setOpen(false)}>
            {job?.state === 'completed' ? 'Done' : 'Close'}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  )
}
