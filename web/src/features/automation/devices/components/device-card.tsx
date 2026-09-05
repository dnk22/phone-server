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
      <Card className='gap-0 overflow-hidden rounded-lg border-border/80 py-0 transition-colors hover:border-foreground/20'>
        <div className='flex min-h-[4.5rem] items-center justify-between gap-3 border-b bg-muted/20 px-4 py-3'>
          <div className='min-w-0'>
            <h3 className='truncate text-base font-semibold'>{device.name}</h3>
            <div className='mt-1 flex min-w-0 items-center gap-2 text-xs text-muted-foreground'>
              <span className='truncate'>
                {device.android_version
                  ? `Android ${device.android_version}`
                  : 'Android unknown'}
              </span>
              <span className='size-1 shrink-0 rounded-full bg-muted-foreground/60' />
              <span className='shrink-0'>{device.connection_label}</span>
            </div>
          </div>
          <div className='flex shrink-0 items-center gap-2'>
            <StreamStatusBadge streamState={device.stream_state} />
            <Button
              type='button'
              size='icon'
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

        <div className='grid h-[23rem] grid-cols-[minmax(0,1fr)_minmax(0,1fr)]'>
          <div className='flex min-h-0 flex-col bg-neutral-950'>
            {streamCapable ? (
              expanded ? (
                <div className='min-h-0 flex-1 p-2 bg-neutral-950' />
              ) : (
                <StreamSurface
                  canvasId='card'
                  snapshot={stream.snapshot}
                  canControl={stream.canControl}
                  controlMode
                  className='min-h-0 flex-1 p-2'
                  onRetry={() => void stream.retry()}
                  onCanvasReady={stream.setCanvasElement}
                  onTouch={stream.sendTouch}
                  onScroll={stream.sendScroll}
                />
              )
            ) : (
              <div className='flex min-h-0 flex-1 flex-col items-center justify-center gap-2 rounded-md border border-white/10 px-4 text-center text-neutral-400'>
                <MonitorOff className='size-6' />
                <span className='text-xs'>Streaming unavailable</span>
              </div>
            )}
            <DeviceControls
              canControl={stream.canControl}
              canRestart={streamCapable}
              className='border-neutral-800 text-neutral-300'
              onNavigate={stream.sendNavigation}
              onRestart={() => void stream.retry()}
            />
          </div>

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
