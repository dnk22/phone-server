import { Maximize2, MonitorOff } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { useDeviceStream } from '../hooks/use-device-stream'
import { type AutomationDevice } from '../types/device.types'
import { DeviceControls } from './device-controls'
import { DeviceExpandedDialog } from './device-expanded-dialog'
import { DeviceTabs } from './device-tabs'
import { StreamStatusBadge } from './stream-status-badge'
import { StreamSurface } from './stream-surface'

type DeviceCardProps = {
  device: AutomationDevice
  expanded: boolean
  onExpandedChange: (expanded: boolean) => void
}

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
      <Card className='gap-0 overflow-hidden py-0'>
        <div className='flex min-h-14 items-center justify-between gap-3 border-b px-4 py-3'>
          <div className='min-w-0'>
            <h3 className='truncate text-sm font-semibold'>{device.name}</h3>
            <p className='truncate text-xs text-muted-foreground'>
              {device.model ?? 'Unknown model'}
            </p>
          </div>
          <div className='flex shrink-0 items-center gap-2'>
            <StreamStatusBadge streamState={device.stream_state} />
            <Button
              type='button'
              size='icon-sm'
              variant='ghost'
              disabled={!streamCapable}
              title='Expand device'
              onClick={() => onExpandedChange(true)}
            >
              <Maximize2 />
              <span className='sr-only'>Expand device</span>
            </Button>
          </div>
        </div>

        <div className='grid min-h-64 grid-cols-[minmax(140px,0.85fr)_minmax(0,1.15fr)]'>
          {streamCapable ? (
            expanded ? (
              <div className='min-h-64 border-r bg-neutral-950' />
            ) : (
              <StreamSurface
                canvasId='card'
                snapshot={stream.snapshot}
                canControl={stream.canControl}
                controlMode
                className='min-h-64 border-r'
                onRetry={() => void stream.retry()}
                onCanvasReady={stream.setCanvasElement}
                onTouch={stream.sendTouch}
                onScroll={stream.sendScroll}
              />
            )
          ) : (
            <div className='flex min-h-64 flex-col items-center justify-center gap-2 border-r bg-neutral-950 px-4 text-center text-neutral-400'>
              <MonitorOff className='size-6' />
              <span className='text-xs'>Streaming unavailable</span>
            </div>
          )}
          <div className='min-w-0 overflow-hidden px-3 pb-3'>
            <DeviceTabs device={device} />
          </div>
        </div>

        <DeviceControls
          canControl={stream.canControl}
          canRestart={streamCapable}
          onNavigate={stream.sendNavigation}
          onRestart={() => void stream.retry()}
        />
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
