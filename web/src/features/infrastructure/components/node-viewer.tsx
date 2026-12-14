import { Viewer } from '@/features/automation/devices/components/device-card'
import { useDeviceStream } from '@/features/automation/devices/hooks/use-device-stream'
import { type Node, state, usePermissions } from '../nodes'
import { Deployment } from './deployment'

export function NodeViewer({ node }: { node: Node }) {
  const { data } = usePermissions()
  const enabled = !!(
    node.stream_available &&
    state(node) === 'Online' &&
    (data?.is_system_admin || data?.permissions.includes('auto.device.view'))
  )
  const stream = useDeviceStream({
    deviceId: node.device_id,
    profile: 'focus',
    enabled,
  })
  const meta = stream.snapshot.metadata
  return (
    <section
      aria-label='Device screen'
      className='grid h-[min(70vh,36rem)] min-w-0 grid-rows-[auto_1fr] overflow-hidden rounded-lg border bg-card'
    >
      <div className='flex flex-wrap items-center justify-between gap-2 p-2'>
        <span className='font-mono text-xs'>
          {meta
            ? meta.width + ' × ' + meta.height
            : (node.resolution ?? 'Unavailable')}
        </span>
        {(data?.is_system_admin ||
          data?.permissions.includes('infra.nodes.deploy')) && (
          <Deployment node={node} admin={data.is_system_admin} />
        )}
      </div>
      <Viewer
        device={node}
        stream={stream}
        expanded={false}
        streamCapable={enabled}
      />
    </section>
  )
}
