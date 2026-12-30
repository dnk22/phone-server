import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/services/api/api-client'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { freshObservation } from '../connectivity'
import { type Node, endpoint } from '../nodes'

type Setting = {
  kind: 'boolean' | 'integer' | 'enum'
  required: boolean
  minimum: number | null
  maximum: number | null
  choices: string[]
}
type Item = {
  release: string
  manifest: {
    id: string
    title: string
    version: string
    kind: string
    capabilities: string[]
    operations: string[]
    config: Record<string, Setting>
    affects_connectivity: boolean
  }
}
type Observation = {
  installed: boolean | null
  version: string | null
  enabled: boolean | null
  running: boolean | null
  configured: boolean | null
  health: string
  readiness: string
  observed_at: string | null
}
type Status = { result: string; observation: Observation }
type Job = {
  id: string
  operation: string
  release: string
  state: string
  version: number
  active: boolean
  groups: string[]
  logs: { at: string; message: string; level: string }[]
  manual_instruction: string | null
  allowed_actions: string[]
}
const disruptive = new Set([
  'uninstall',
  'rollback',
  'update',
  'stop',
  'restart',
  'disable',
  'configure',
])
const truth = (v: boolean | null | undefined) =>
  v == null ? 'Unknown' : v ? 'Yes' : 'No'

function ExtensionDialog({
  node,
  item,
  admin,
  onClose,
}: {
  node: Node
  item: Item
  admin: boolean
  onClose: () => void
}) {
  const qc = useQueryClient()
  const url =
    endpoint +
    '/' +
    node.device_id +
    '/extensions/' +
    item.manifest.id +
    '/deployment'
  const [operation, setOperation] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [config, setConfig] = useState<
    Record<string, boolean | number | string>
  >({})
  const [requestId, setRequestId] = useState(() => crypto.randomUUID())
  const job = useQuery({
    queryKey: ['infra', 'extension-job', url],
    queryFn: async () => (await apiClient.get<Job | null>(url)).data,
    retry: false,
    refetchInterval: (q) => (q.state.data?.active ? 2000 : false),
  })
  const mutation = useMutation({
    retry: false,
    mutationFn: async (action: string) =>
      (
        await apiClient.post<Job>(
          action === 'start' ? url : url + '/' + job.data?.id,
          action === 'start'
            ? {
                request_id: requestId,
                operation,
                release: item.release,
                config,
                confirm: confirmation,
              }
            : { version: job.data?.version, action, confirm: confirmation }
        )
      ).data,
    onSuccess: (data) => {
      qc.setQueryData(['infra', 'extension-job', url], data)
      setOperation('')
      setConfirmation('')
      setRequestId(crypto.randomUUID())
      void qc.invalidateQueries({
        queryKey: ['infra', 'extension-status', node.device_id],
      })
      void qc.invalidateQueries({ queryKey: ['infra', 'nodes'] })
    },
    onError: () => {
      void job.refetch()
    },
  })
  const j = job.data
  const fields =
    operation === 'setup' || operation === 'configure'
      ? Object.entries(item.manifest.config)
      : []
  const invalid = fields.some(([k, s]) => {
    const v = config[k]
    return v === undefined
      ? s.required
      : s.kind === 'integer'
        ? typeof v !== 'number' ||
          !Number.isInteger(v) ||
          v < (s.minimum ?? 0) ||
          v > (s.maximum ?? 0)
        : s.kind === 'enum'
          ? typeof v !== 'string' || !s.choices.includes(v)
          : s.kind === 'boolean'
            ? typeof v !== 'boolean'
            : true
  })
  const risk = disruptive.has(j?.active ? j.operation : operation)
  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
    >
      <DialogContent className='max-h-[85vh] overflow-y-auto'>
        <DialogHeader>
          <DialogTitle>{item.manifest.title}</DialogTitle>
          <DialogDescription>
            {node.name} · {node.device_id} · Reviewed v{item.manifest.version}
          </DialogDescription>
        </DialogHeader>
        {job.isError ? (
          <p role='alert'>Job unavailable or not authorized.</p>
        ) : job.isPending ? (
          <p>Loading job…</p>
        ) : (
          <>
            {j && (
              <section className='space-y-2 text-sm'>
                <p>
                  {j.operation} · {j.state} · Revision {j.version}
                </p>
                <p>Stages: {j.groups.join(' · ')}</p>
                {j.manual_instruction && (
                  <p className='rounded-md border p-2'>
                    {j.manual_instruction}
                  </p>
                )}
                <pre className='max-h-48 overflow-auto rounded-md border p-2 text-xs break-words whitespace-pre-wrap'>
                  {j.logs
                    .map(
                      (l) =>
                        new Date(l.at).toLocaleTimeString() +
                        ' [' +
                        l.level +
                        '] ' +
                        l.message
                    )
                    .join('\n')}
                </pre>
              </section>
            )}
            {!j?.active && (
              <>
                <label className='text-xs'>
                  Operation
                  <select
                    className='w-full rounded-md border bg-background p-2 text-sm'
                    value={operation}
                    disabled={mutation.isPending}
                    onChange={(e) => {
                      setOperation(e.target.value)
                      setConfig({})
                      setRequestId(crypto.randomUUID())
                    }}
                  >
                    <option value=''>Select reviewed operation</option>
                    {item.manifest.operations.map((op) => (
                      <option key={op} disabled={disruptive.has(op) && !admin}>
                        {op}
                      </option>
                    ))}
                  </select>
                </label>
                {fields.map(([k, s]) => (
                  <label key={k} className='block text-xs'>
                    {k}
                    {s.required ? ' (required)' : ''}
                    {s.kind === 'boolean' ? (
                      <select
                        className='block rounded-md border bg-background p-2'
                        value={config[k] === undefined ? '' : String(config[k])}
                        onChange={(e) => {
                          setConfig((c) => {
                            const n = { ...c }
                            if (e.target.value === '') delete n[k]
                            else n[k] = e.target.value === 'true'
                            return n
                          })
                          setRequestId(crypto.randomUUID())
                        }}
                      >
                        <option value=''>Select</option>
                        <option value='true'>Yes</option>
                        <option value='false'>No</option>
                      </select>
                    ) : s.kind === 'enum' ? (
                      <select
                        className='block rounded-md border bg-background p-2'
                        value={String(config[k] ?? '')}
                        onChange={(e) => {
                          setConfig((c) => ({ ...c, [k]: e.target.value }))
                          setRequestId(crypto.randomUUID())
                        }}
                      >
                        <option value=''>Select</option>
                        {s.choices.map((v) => (
                          <option key={v}>{v}</option>
                        ))}
                      </select>
                    ) : s.kind === 'integer' ? (
                      <Input
                        type='number'
                        min={s.minimum ?? undefined}
                        max={s.maximum ?? undefined}
                        value={String(config[k] ?? '')}
                        onChange={(e) => {
                          setConfig((c) => ({
                            ...c,
                            [k]:
                              e.target.value === ''
                                ? ''
                                : Number(e.target.value),
                          }))
                          setRequestId(crypto.randomUUID())
                        }}
                      />
                    ) : (
                      <p>Unsupported setting</p>
                    )}
                  </label>
                ))}
              </>
            )}
            {(risk || j?.allowed_actions.includes('rollback')) && (
              <label className='block text-xs'>
                Confirm exact target: {node.device_id}
                <Input
                  value={confirmation}
                  onChange={(e) => setConfirmation(e.target.value)}
                />
              </label>
            )}
            {mutation.isError && (
              <p role='alert' className='text-xs text-destructive'>
                Operation unconfirmed. Recheck job and target; retry only the
                same intent.
              </p>
            )}
            <div className='flex flex-wrap gap-2'>
              {j?.active ? (
                j.allowed_actions.map((a) => (
                  <Button
                    key={a}
                    size='sm'
                    variant='outline'
                    disabled={
                      mutation.isPending ||
                      ((a === 'rollback' || (a === 'continue' && risk)) &&
                        (!admin || confirmation !== node.device_id))
                    }
                    onClick={() => mutation.mutate(a)}
                  >
                    {a}
                  </Button>
                ))
              ) : (
                <Button
                  size='sm'
                  disabled={
                    !operation ||
                    invalid ||
                    mutation.isPending ||
                    !!node.revoked_at ||
                    (risk && (!admin || confirmation !== node.device_id))
                  }
                  onClick={() => mutation.mutate('start')}
                >
                  Start operation
                </Button>
              )}
              <Button size='sm' variant='outline' onClick={() => job.refetch()}>
                Recheck job
              </Button>
            </div>
          </>
        )}
      </DialogContent>
    </Dialog>
  )
}

export function ExtensionsPanel({
  node,
  admin,
  canManage,
  onPause,
  onBusy,
}: {
  node: Node
  admin: boolean
  canManage: boolean
  onPause?: () => void
  onBusy?: (busy: boolean) => void
}) {
  const [selected, setSelected] = useState<Item | null>(null)
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(timer)
  }, [])
  useEffect(() => {
    onBusy?.(!!selected)
    return () => onBusy?.(false)
  }, [selected, onBusy])
  const catalog = useQuery({
    queryKey: ['infra', 'extension-catalog'],
    queryFn: async () =>
      (await apiClient.get<Item[]>('/infrastructure/extensions')).data,
    staleTime: 60000,
    retry: false,
  })
  const status = useQuery({
    queryKey: [
      'infra',
      'extension-status',
      node.device_id,
      catalog.data?.map((i) => i.release),
    ],
    enabled: !!catalog.data,
    retry: false,
    queryFn: async () => {
      const results: Record<string, Status | null> = {}
      for (const item of catalog.data ?? []) {
        try {
          results[item.manifest.id] = (
            await apiClient.get<Status>(
              endpoint +
                '/' +
                node.device_id +
                '/extensions/' +
                item.manifest.id
            )
          ).data
        } catch {
          results[item.manifest.id] = null
        }
      }
      return results
    },
  })
  return (
    <div className='space-y-3'>
      <div className='flex items-center justify-between gap-2'>
        <h3 className='text-sm font-semibold'>Reviewed extensions</h3>
        <Button
          size='sm'
          variant='outline'
          disabled={status.isFetching}
          onClick={() => {
            void catalog.refetch()
            void status.refetch()
          }}
        >
          Recheck
        </Button>
      </div>
      {catalog.isError ? (
        <p role='alert'>Catalog unavailable.</p>
      ) : catalog.isPending ? (
        <p>Loading catalog…</p>
      ) : (
        catalog.data?.map((item) => {
          const s = status.data?.[item.manifest.id]
          const o = s?.observation
          const fresh = freshObservation(o?.observed_at, now)
          return (
            <section
              key={item.manifest.id}
              className='space-y-2 rounded-md border bg-card p-3'
            >
              <div className='flex justify-between gap-2'>
                <h4 className='text-sm font-semibold'>{item.manifest.title}</h4>
                <Badge variant='outline'>
                  {fresh ? s?.result : o?.observed_at ? 'stale' : 'unknown'}
                </Badge>
              </div>
              <p className='text-xs text-muted-foreground'>
                {item.manifest.kind} · Reviewed v{item.manifest.version} ·
                Observed version {o?.version ?? 'unknown'}
              </p>
              <p className='text-xs'>
                {item.manifest.capabilities.join(' · ')}
              </p>
              <dl className='space-y-1 text-xs'>
                <div>Readiness: {fresh ? o?.readiness : 'unknown'}</div>
                {item.manifest.kind !== 'setup-only' && (
                  <div>
                    Installed: {truth(o?.installed)} · Running:{' '}
                    {truth(o?.running)} · Enabled: {truth(o?.enabled)}
                  </div>
                )}
                <div>
                  Configured: {truth(o?.configured)} · Health:{' '}
                  {o?.health ?? 'unknown'}
                </div>
                <div>
                  Observed:{' '}
                  {o?.observed_at
                    ? new Date(o.observed_at).toLocaleString()
                    : 'Unavailable'}
                </div>
              </dl>
              <p className='text-xs'>
                Reviewed operations: {item.manifest.operations.join(', ')}
              </p>
              {canManage && !node.revoked_at ? (
                <Button
                  size='sm'
                  variant='outline'
                  onClick={() => {
                    onPause?.()
                    setSelected(item)
                  }}
                >
                  Manage / view job
                </Button>
              ) : (
                <p className='text-xs text-muted-foreground'>Read only</p>
              )}
            </section>
          )
        })
      )}
      {selected && (
        <ExtensionDialog
          key={selected.manifest.id}
          node={node}
          item={selected}
          admin={admin}
          onClose={() => {
            setSelected(null)
            void status.refetch()
          }}
        />
      )}
    </div>
  )
}
