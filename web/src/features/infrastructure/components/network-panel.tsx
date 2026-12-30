import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/services/api/api-client'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { moveOrigin } from '../connectivity'
import { type Node, endpoint } from '../nodes'
import { CopyValue } from './copy-value'

type Choice = 'inherit' | 'allow' | 'deny'
type Desired = {
  lan_access: Choice
  wan_stream: Choice
  agent_discovery: 'inherit' | 'enable' | 'disable'
  fallback_origin_ids: string[]
}
type Options = {
  enabled: boolean
  lan_configured: boolean
  overlay_configured: boolean
  discovery_configured: boolean
  origin_catalog_revision: string
  origins: { id: string; origin: string; kind: string }[]
}
type Policy = {
  version: number
  agent_id: string | null
  usb_associated: boolean
  editable: boolean
  status: string
  setup_pending: boolean
  desired: Desired
  effective: {
    lan_allowed: boolean | null
    wan_stream_allowed: boolean | null
    lan_source: string
    wan_source: string
    applied_revision: number | null
    observed_at: string | null
  }
}
type Setup = {
  version: number
  master_endpoints: string[]
  master_lan_origins: string[]
  master_discovery_enabled: boolean | null
  instruction: string
}
type Candidate = { usb_device_id: string; name: string; model: string | null }
type Draft = {
  desired: Desired
  version: number
  revision: string
  requestId: string
}
const root = '/infrastructure/network'
const choices = ['inherit', 'allow', 'deny'] as const
const selectClass = 'w-full rounded-md border bg-background px-2 py-2 text-sm'
const show = (v: boolean | null | undefined) =>
  v == null ? 'Unknown' : v ? 'Allowed' : 'Denied'

export function NetworkPanel({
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
  const qc = useQueryClient()
  const url = endpoint + '/' + node.device_id
  const path = url + '/network-policy'
  const key = ['infra', 'network-policy', node.device_id, path]
  const opts = useQuery({
    queryKey: ['infra', 'network-options'],
    queryFn: async () => (await apiClient.get<Options>(root + '/options')).data,
    staleTime: 30000,
    retry: false,
  })
  const policy = useQuery({
    queryKey: key,
    queryFn: async () => (await apiClient.get<Policy>(path)).data,
    refetchInterval: 5000,
    retry: false,
  })
  const [draft, setDraft] = useState<Draft | null>(null)
  const [confirm, setConfirm] = useState('')
  const [associate, setAssociate] = useState(false)
  const [candidate, setCandidate] = useState('')
  const [physical, setPhysical] = useState(false)
  const busy = !!draft || associate
  useEffect(() => {
    onBusy?.(busy)
    return () => onBusy?.(false)
  }, [busy, onBusy])
  const candidates = useQuery({
    queryKey: ['infra', 'usb-candidates'],
    queryFn: async () =>
      (await apiClient.get<Candidate[]>(root + '/usb-candidates')).data,
    enabled: admin && associate,
    retry: false,
  })
  const refresh = () => {
    void qc.invalidateQueries({ queryKey: key })
    void qc.invalidateQueries({ queryKey: ['infra', 'nodes'] })
    void qc.invalidateQueries({ queryKey: ['infra', 'usb-candidates'] })
  }
  const save = useMutation({
    retry: false,
    mutationFn: async (d: Draft) =>
      (
        await apiClient.put<Policy>(path, {
          ...d.desired,
          expected_version: d.version,
          origin_catalog_revision: d.revision,
          request_id: d.requestId,
          confirm_device_id: confirm,
        })
      ).data,
    onSuccess: () => {
      setDraft(null)
      setConfirm('')
      refresh()
    },
  })
  const link = useMutation({
    retry: false,
    mutationFn: async () =>
      apiClient.post(url + '/usb-association', {
        usb_device_id: candidate,
        expected_agent_id: policy.data?.agent_id,
        confirm_device_id: confirm,
        physical_verified: physical,
      }),
    onSuccess: () => {
      setAssociate(false)
      setConfirm('')
      refresh()
    },
  })
  const setup = useMutation({
    retry: false,
    mutationFn: async () => (await apiClient.get<Setup>(path + '/setup')).data,
  })
  const edit = (desired: Partial<Desired>) =>
    setDraft(
      (d) =>
        d && {
          ...d,
          desired: { ...d.desired, ...desired },
          requestId: crypto.randomUUID(),
        }
    )
  const p = policy.data
  const options = opts.data
  const stale =
    draft &&
    (draft.version !== p?.version ||
      draft.revision !== options?.origin_catalog_revision)
  return (
    <div className='space-y-3'>
      <section className='space-y-2 rounded-md border p-3'>
        <h3 className='text-sm font-semibold'>Connection & readiness</h3>
        {(
          [
            'management',
            'usb',
            'lan',
            'tailscale',
            'ssh',
            'stream_target',
          ] as const
        ).map((kind) => {
          const value = node.connectivity?.[kind]
          return (
            <div
              key={kind}
              className='flex flex-wrap justify-between gap-2 border-t pt-2 text-xs'
            >
              <span className='capitalize'>{kind.replace('_', ' ')}</span>
              <div className='text-right'>
                <Badge variant='outline'>{value?.state ?? 'unknown'}</Badge>{' '}
                {value?.transport ?? ''}
                {value?.observed_at && (
                  <div className='text-muted-foreground'>
                    {new Date(value.observed_at).toLocaleString()}
                  </div>
                )}
                {value?.reason && (
                  <div className='text-muted-foreground'>{value.reason}</div>
                )}
              </div>
            </div>
          )
        })}
        <p className='text-xs'>
          Stream service: {node.connectivity?.stream_service ?? 'unknown'} ·
          Active capture:{' '}
          {node.connectivity?.capture_transport ?? 'none verified'}
        </p>
      </section>
      <section className='space-y-3 rounded-md border p-3'>
        <div className='flex flex-wrap items-center justify-between gap-2'>
          <h3 className='text-sm font-semibold'>Network settings</h3>
          <Button
            size='sm'
            variant='outline'
            onClick={() => {
              void policy.refetch()
              void opts.refetch()
            }}
          >
            Refresh
          </Button>
        </div>
        {policy.isError || opts.isError ? (
          <p role='alert' className='text-sm text-destructive'>
            Policy unavailable. No changes permitted.
          </p>
        ) : !p || !options ? (
          <p>Loading policy…</p>
        ) : (
          <>
            <p className='text-xs'>
              Revision {p.version} · {p.status} · USB{' '}
              {p.usb_associated ? 'associated' : 'not associated'}
            </p>
            <dl className='space-y-1 text-xs'>
              <div>
                LAN: {p.desired.lan_access} → {show(p.effective.lan_allowed)} (
                {p.effective.lan_source})
              </div>
              <div>
                WAN stream: {p.desired.wan_stream} →{' '}
                {show(p.effective.wan_stream_allowed)} ({p.effective.wan_source}
                )
              </div>
              <div>Discovery: {p.desired.agent_discovery}</div>
              <div>
                Fallbacks:{' '}
                {p.desired.fallback_origin_ids
                  .map(
                    (id) =>
                      options.origins.find((o) => o.id === id)?.origin ??
                      'Removed approved origin'
                  )
                  .join(', ') || 'Inherited'}
              </div>
              <div>
                Effective revision: {p.effective.applied_revision ?? 'unknown'}
              </div>
            </dl>
            {!admin || !p.editable || !options.enabled ? (
              <p className='text-xs text-muted-foreground'>
                Read only: administrator, enabled Master policy and verified
                enrolled target required.
              </p>
            ) : (
              !draft &&
              !associate && (
                <Button
                  size='sm'
                  onClick={() => {
                    onPause?.()
                    setConfirm('')
                    save.reset()
                    setup.reset()
                    setDraft({
                      desired: p.desired,
                      version: p.version,
                      revision: options.origin_catalog_revision,
                      requestId: crypto.randomUUID(),
                    })
                  }}
                >
                  Edit network policy
                </Button>
              )
            )}
            {draft && (
              <div className='space-y-3 border-t pt-3'>
                {(['lan_access', 'wan_stream'] as const).map((field) => (
                  <label className='block space-y-1 text-xs' key={field}>
                    {field === 'lan_access' ? 'LAN access' : 'WAN stream'}
                    <select
                      className={selectClass}
                      value={draft.desired[field]}
                      disabled={save.isPending}
                      onChange={(e) =>
                        edit({ [field]: e.target.value as Choice })
                      }
                    >
                      {choices.map((v) => (
                        <option
                          key={v}
                          value={v}
                          disabled={
                            v === 'allow' &&
                            (!p.usb_associated ||
                              !(field === 'lan_access'
                                ? options.lan_configured
                                : options.overlay_configured))
                          }
                        >
                          {v}
                        </option>
                      ))}
                    </select>
                  </label>
                ))}
                <label className='block space-y-1 text-xs'>
                  Agent discovery (assisted setup)
                  <select
                    className={selectClass}
                    value={draft.desired.agent_discovery}
                    disabled={save.isPending}
                    onChange={(e) =>
                      edit({
                        agent_discovery: e.target
                          .value as Desired['agent_discovery'],
                      })
                    }
                  >
                    <option>inherit</option>
                    <option disabled={!options.discovery_configured}>
                      enable
                    </option>
                    <option>disable</option>
                  </select>
                </label>
                <fieldset
                  className='space-y-1 text-xs'
                  disabled={save.isPending}
                >
                  <legend>Approved fallback origins (ordered)</legend>
                  {options.origins.map((o) => (
                    <label
                      key={o.id}
                      className='flex items-center gap-2 break-all'
                    >
                      <input
                        type='checkbox'
                        checked={draft.desired.fallback_origin_ids.includes(
                          o.id
                        )}
                        onChange={(e) =>
                          edit({
                            fallback_origin_ids: e.target.checked
                              ? [...draft.desired.fallback_origin_ids, o.id]
                              : draft.desired.fallback_origin_ids.filter(
                                  (id) => id !== o.id
                                ),
                          })
                        }
                      />
                      {o.origin} ({o.kind})
                    </label>
                  ))}
                  {draft.desired.fallback_origin_ids.map((id, i, all) => (
                    <div key={id} className='flex items-center gap-2'>
                      <span className='flex-1 break-all'>
                        {i + 1}.{' '}
                        {options.origins.find((o) => o.id === id)?.origin ??
                          'Removed origin'}
                      </span>
                      <Button
                        size='sm'
                        variant='outline'
                        disabled={i === 0}
                        aria-label={'Move origin ' + (i + 1) + ' up'}
                        onClick={() => {
                          edit({ fallback_origin_ids: moveOrigin(all, i) })
                        }}
                      >
                        ↑
                      </Button>
                      <Button
                        size='sm'
                        variant='outline'
                        onClick={() =>
                          edit({
                            fallback_origin_ids: all.filter((x) => x !== id),
                          })
                        }
                      >
                        Remove
                      </Button>
                    </div>
                  ))}
                </fieldset>
                <p className='text-xs text-muted-foreground'>
                  Save does not reconfigure the Agent. Route reductions and
                  assisted changes require verified USB SSH recovery. Close
                  other viewers before saving.
                </p>
                <label className='block text-xs'>
                  Confirm device ID: {node.device_id}
                  <Input
                    value={confirm}
                    onChange={(e) => setConfirm(e.target.value)}
                    disabled={save.isPending}
                  />
                </label>
                {stale && (
                  <p role='alert' className='text-xs text-destructive'>
                    Revision changed. Cancel and reload before editing.
                  </p>
                )}
                {save.isError && (
                  <p role='alert' className='text-xs text-destructive'>
                    Save not confirmed. Check revision, USB recovery, overlay
                    and concurrent jobs. Retry unchanged to reuse the request
                    ID.
                  </p>
                )}
                <div className='flex gap-2'>
                  <Button
                    size='sm'
                    disabled={
                      save.isPending ||
                      !!stale ||
                      confirm !== node.device_id ||
                      !p.editable ||
                      policy.isError ||
                      opts.isError
                    }
                    onClick={() => save.mutate(draft)}
                  >
                    Save policy
                  </Button>
                  <Button
                    size='sm'
                    variant='outline'
                    disabled={save.isPending}
                    onClick={() => {
                      setDraft(null)
                      setConfirm('')
                    }}
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            )}
            {admin &&
              !p.usb_associated &&
              p.agent_id &&
              !node.revoked_at &&
              !draft && (
                <div className='space-y-2 border-t pt-3'>
                  {!associate ? (
                    <Button
                      size='sm'
                      variant='outline'
                      onClick={() => {
                        onPause?.()
                        setAssociate(true)
                        setConfirm('')
                        setCandidate('')
                        setPhysical(false)
                        link.reset()
                      }}
                    >
                      Associate physical USB
                    </Button>
                  ) : (
                    <>
                      <label className='block text-xs'>
                        Authorized USB candidate
                        <select
                          className={selectClass}
                          value={candidate}
                          onChange={(e) => setCandidate(e.target.value)}
                        >
                          <option value=''>Select physical device</option>
                          {candidates.data?.map((c) => (
                            <option
                              key={c.usb_device_id}
                              value={c.usb_device_id}
                            >
                              {c.name} · {c.model} · {c.usb_device_id}
                            </option>
                          ))}
                        </select>
                      </label>
                      {candidates.isError && (
                        <p role='alert'>USB candidates unavailable</p>
                      )}
                      <label className='flex gap-2 text-xs'>
                        <input
                          type='checkbox'
                          checked={physical}
                          onChange={(e) => setPhysical(e.target.checked)}
                        />{' '}
                        I physically verified this is the same phone.
                      </label>
                      <label className='block text-xs'>
                        Confirm {node.device_id}
                        <Input
                          value={confirm}
                          onChange={(e) => setConfirm(e.target.value)}
                        />
                      </label>
                      {link.isError && (
                        <p role='alert' className='text-xs text-destructive'>
                          Association not confirmed; recheck target and active
                          jobs.
                        </p>
                      )}
                      <div className='flex gap-2'>
                        <Button
                          size='sm'
                          disabled={
                            !candidate ||
                            !physical ||
                            confirm !== node.device_id ||
                            link.isPending ||
                            candidates.isError
                          }
                          onClick={() => link.mutate()}
                        >
                          Associate
                        </Button>
                        <Button
                          size='sm'
                          variant='outline'
                          disabled={link.isPending}
                          onClick={() => setAssociate(false)}
                        >
                          Cancel
                        </Button>
                      </div>
                    </>
                  )}
                </div>
              )}
            {admin && p.setup_pending && !draft && (
              <>
                <Button
                  size='sm'
                  variant='outline'
                  disabled={setup.isPending}
                  onClick={() => setup.mutate()}
                >
                  Prepare assisted setup
                </Button>
                {setup.isError && (
                  <p role='alert'>
                    Setup unavailable; recheck approved origins.
                  </p>
                )}
                {setup.data && setup.data.version === p.version && (
                  <div className='space-y-2 text-xs'>
                    <p>{setup.data.instruction}</p>
                    {Object.entries({
                      MASTER_ENDPOINTS: setup.data.master_endpoints.join(','),
                      MASTER_LAN_ORIGINS:
                        setup.data.master_lan_origins.join(','),
                      MASTER_DISCOVERY_ENABLED:
                        setup.data.master_discovery_enabled == null
                          ? 'inherit'
                          : String(setup.data.master_discovery_enabled),
                    }).map(([label, value]) => (
                      <div key={label} className='break-all'>
                        {label}: {value}
                        <CopyValue value={value} label={label} />
                      </div>
                    ))}
                  </div>
                )}
              </>
            )}
          </>
        )}
      </section>
    </div>
  )
}
