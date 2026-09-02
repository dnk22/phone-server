import { BatteryCharging, BatteryMedium } from 'lucide-react'
import { type AutomationDevice } from '../types/device.types'
import {
  formatLastSeen,
  formatStreamState,
} from '../utils/device-formatters'

type InformationRowProps = {
  label: string
  value: React.ReactNode
}

function InformationRow({ label, value }: InformationRowProps) {
  return (
    <div className='flex items-start justify-between gap-3 border-b py-2 last:border-0'>
      <dt className='text-xs text-muted-foreground'>{label}</dt>
      <dd className='text-right text-xs font-medium'>{value}</dd>
    </div>
  )
}

export function DeviceInformation({ device }: { device: AutomationDevice }) {
  const BatteryIcon = device.charging ? BatteryCharging : BatteryMedium

  return (
    <dl className='px-1'>
      <InformationRow label='Model' value={device.model ?? 'Unknown'} />
      <InformationRow
        label='Android'
        value={device.android_version ?? 'Unknown'}
      />
      <InformationRow
        label='Resolution'
        value={device.resolution ?? 'Unknown'}
      />
      <InformationRow
        label='Battery'
        value={
          <span className='inline-flex items-center gap-1'>
            <BatteryIcon className='size-3.5' />
            {device.battery == null ? 'Unknown' : `${device.battery}%`}
          </span>
        }
      />
      <InformationRow
        label='Connection'
        value={device.connection_label}
      />
      <InformationRow
        label='Stream status'
        value={formatStreamState(device.stream_state)}
      />
      <InformationRow
        label='Last seen'
        value={formatLastSeen(device.last_seen_at)}
      />
    </dl>
  )
}
