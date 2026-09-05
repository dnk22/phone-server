import { BatteryMedium, ChevronRight } from 'lucide-react'
import { type MobileDeviceListProps } from '../types/device-component.types'
import { StreamStatusBadge } from './stream-status-badge'

export function MobileDeviceList({ devices, onSelect }: MobileDeviceListProps) {
  return (
    <div className='divide-y border-y md:hidden'>
      {devices.map((device) => (
        <button
          key={device.device_id}
          type='button'
          className='flex min-h-20 w-full items-center gap-3 px-1 py-3 text-left transition-colors hover:bg-muted/50 disabled:opacity-60'
          disabled={!device.stream_available}
          onClick={() => onSelect(device)}
        >
          <div className='min-w-0 flex-1'>
            <div className='mb-1.5 flex items-center justify-between gap-3'>
              <span className='truncate text-sm font-semibold'>
                {device.model ?? 'Unknown model'}
              </span>
            </div>
            <p className='flex items-center gap-1.5 truncate text-xs text-muted-foreground'>
              <span className='truncate'>
                {device.android_version
                  ? `Android ${device.android_version}`
                  : 'Android unknown'}
              </span>
              <span className='size-1 rounded-full bg-muted-foreground/60' />
              <span className='shrink-0'>{device.connection_label}</span>
              <span className='size-1 rounded-full bg-muted-foreground/60' />
              <span className='inline-flex shrink-0 items-center gap-1'>
                <BatteryMedium className='size-3' />
                {device.battery == null ? '--' : `${device.battery}%`}
              </span>
            </p>
          </div>
          <StreamStatusBadge streamState={device.stream_state} />

          <ChevronRight className='size-4 shrink-0 text-muted-foreground' />
        </button>
      ))}
    </div>
  )
}
