import { Maximize2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { type DeviceCardHeaderProps } from '../../types/device-component.types'
import { StreamStatusBadge } from '../stream-status-badge'

export function DeviceCardHeader({
  device,
  streamCapable,
  onExpand,
}: DeviceCardHeaderProps) {
  return (
    <div className='flex min-h-[4.5rem] items-center justify-between gap-3 border-b bg-muted/20 px-4 py-3'>
      <div className='min-w-0'>
        <h3 className='truncate text-base font-semibold'>
          {device.model ?? 'Unknown model'}
        </h3>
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
          onClick={onExpand}
        >
          <Maximize2 />
          <span className='sr-only'>Expand device</span>
        </Button>
      </div>
    </div>
  )
}
