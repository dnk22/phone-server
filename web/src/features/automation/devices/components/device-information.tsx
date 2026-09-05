import { BatteryCharging, BatteryMedium } from 'lucide-react'
import { useHealthFreshness } from '../hooks/use-health-freshness'
import { type AutomationDevice } from '../types/device.types'
import {
  formatBattery,
  formatPercent,
  formatResourceUsage,
  formatTemperature,
  formatUptime,
} from '../utils/device-health-formatters'

type InformationRowProps = {
  label: string
  value: React.ReactNode
}

function InformationRow({ label, value }: InformationRowProps) {
  return (
    <div className='flex min-h-9 items-center justify-between gap-4 border-b px-4 py-2 transition-colors odd:bg-muted/15 hover:bg-muted/30 last:border-b-0'>
      <dt className='shrink-0 text-xs text-muted-foreground'>{label}</dt>
      <dd className='min-w-0 text-right text-xs font-medium break-words'>
        {value}
      </dd>
    </div>
  )
}

export function DeviceInformation({ device }: { device: AutomationDevice }) {
  const health = device.health
  const BatteryIcon = health?.battery.charging
    ? BatteryCharging
    : BatteryMedium
  const freshness = useHealthFreshness(health?.updated_at ?? null)

  return (
    <div className='pb-2'>
      <section>
        <dl>
          <InformationRow label='Model' value={device.model ?? 'Unknown'} />
          <InformationRow
            label='Resolution'
            value={device.resolution?.replace('x', ' × ') ?? 'Unknown'}
          />
        </dl>
      </section>

      <section>
        <dl>
          <InformationRow
            label='Battery'
            value={
              <span className='inline-flex items-center gap-1.5'>
                <BatteryIcon className='size-3.5 text-muted-foreground' />
                {formatBattery(
                  health?.battery.level_percent ?? null,
                  health?.battery.charging ?? null
                )}
              </span>
            }
          />
          <InformationRow
            label='Battery temp'
            value={formatTemperature(health?.battery.temperature_c ?? null)}
          />
          <InformationRow
            label='CPU'
            value={formatPercent(health?.cpu.usage_percent ?? null)}
          />
          <InformationRow
            label='CPU temp'
            value={formatTemperature(health?.cpu.temperature_c ?? null)}
          />
          <InformationRow
            label='RAM'
            value={
              health ? formatResourceUsage(health.memory) : '—'
            }
          />
          <InformationRow
            label='Storage'
            value={
              health ? formatResourceUsage(health.storage) : '—'
            }
          />
          <InformationRow
            label='Uptime'
            value={formatUptime(health?.uptime_seconds ?? null)}
          />
        </dl>
        <p className='px-4 pt-2 text-right text-[10px] text-muted-foreground'>
          {freshness ?? 'Waiting for health data'}
        </p>
      </section>
    </div>
  )
}
