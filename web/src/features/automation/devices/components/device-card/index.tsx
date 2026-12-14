import { Card } from '@/components/ui/card'
import { useDeviceStream } from '../../hooks/use-device-stream'
import { type DeviceCardProps } from '../../types/device-component.types'
import { DeviceControls } from '../device-controls'
import { DeviceExpandedDialog } from '../device-expanded-dialog'
import { DeviceTabs } from '../device-tabs'
import { StreamSurface } from '../stream-surface'
import { DeviceCardHeader } from './device-card-header'
import { StreamUnavailable } from './stream-unavailable'

export function DeviceCard({
  device,
  expanded,
  onExpandedChange,
}: DeviceCardProps) {
  const streamCapable = device.stream_available
  const stream = useDeviceStream({
    deviceId: device.device_id,
    profile: 'focus',
    enabled: streamCapable,
  })

  return (
    <>
      <Card className='gap-0 overflow-hidden rounded-lg border-border/80 py-0 transition-colors hover:border-foreground/20'>
        <DeviceCardHeader
          device={device}
          streamCapable={streamCapable}
          onExpand={() => onExpandedChange(true)}
        />

        <div className='grid h-[23rem] grid-cols-[minmax(0,1fr)_minmax(0,1fr)]'>
          <Viewer
            device={device}
            stream={stream}
            expanded={expanded}
            streamCapable={streamCapable}
          />
          <div className='min-h-0 min-w-0 overflow-hidden bg-card'>
            <DeviceTabs device={device} className='h-full' />
          </div>
        </div>
      </Card>

      <DeviceExpandedDialog
        canvasId='expanded'
        device={device}
        open={expanded}
        stream={stream}
        onClose={() => onExpandedChange(false)}
      />
    </>
  )
}

export function Viewer({
  device,
  stream,
  expanded,
  streamCapable,
}: {
  device: { device_id: string; name: string }
  stream: ReturnType<typeof useDeviceStream>
  expanded: boolean
  streamCapable: boolean
}) {
  return (
    <div className='flex min-h-0 flex-col bg-neutral-950'>
      {streamCapable ? (
        expanded ? (
          <div className='min-h-0 flex-1 bg-neutral-950 p-2' />
        ) : (
          <StreamSurface
            canvasId='card'
            snapshot={stream.snapshot}
            canControl={stream.canControl}
            controlMode
            realtimeControls={stream.realtimeControls}
            className='min-h-0 flex-1 p-2'
            onRetry={() => void stream.retry()}
            onCanvasReady={stream.setCanvasElement}
            onTouch={stream.sendTouch}
            onScroll={stream.sendScroll}
          />
        )
      ) : (
        <StreamUnavailable />
      )}
      {streamCapable && (
        <DeviceControls
          deviceId={device.device_id}
          deviceName={device.name}
          canControl={stream.canControl}
          canRestartStream={streamCapable}
          className='border-neutral-800 text-neutral-300'
          onNavigate={stream.sendNavigation}
          onRestartStream={() => void stream.retry()}
        />
      )}
    </div>
  )
}
