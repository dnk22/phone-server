import { Button } from '@/components/ui/button'
import { Viewer } from '@/features/automation/devices/components/device-card'
import { useDeviceStream } from '@/features/automation/devices/hooks/use-device-stream'
import { type Node, state, usePermissions } from '../nodes'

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
        <Button size='sm' disabled>
          Deploy
        </Button>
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
