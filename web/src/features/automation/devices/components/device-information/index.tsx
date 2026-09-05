import {
  Activity,
  BatteryCharging,
  BatteryMedium,
  Clock3,
  Cpu,
  HardDrive,
  MemoryStick,
  // Smartphone,
  Thermometer,
} from 'lucide-react'
import { useHealthFreshness } from '../../hooks/use-health-freshness'
import { type DeviceInformationProps } from '../../types/device-component.types'
import {
  formatPercent,
  formatCpuFrequency,
  formatMemoryMetric,
  formatStorageMetric,
  formatTemperature,
  formatUptime,
} from '../../utils/device-health-formatters'
import { DetailMetric } from './detail-metric'
import { HealthStat } from './health-stat'
import { InformationGroup } from './information-group'

export function DeviceInformation({ device }: DeviceInformationProps) {
  const health = device.health
  const BatteryIcon = health?.battery.charging ? BatteryCharging : BatteryMedium
  const freshness = useHealthFreshness(health?.updated_at ?? null)
  const memory = formatMemoryMetric(health?.memory ?? null)
  const storage = formatStorageMetric(health?.storage ?? null)
  const chargingState =
    health?.battery.charging == null
      ? 'Unavailable'
      : health.battery.charging
        ? 'Charging'
        : 'Discharging'

  return (
    <div className='space-y-4'>
      {/* <InformationGroup icon={Smartphone} label='Device'>
        <div className='flex min-w-0 items-center gap-3 rounded-md bg-background/70 p-3'>
          <span className='flex size-9 shrink-0 items-center justify-center rounded-md bg-muted text-emerald-500 dark:text-emerald-400'>
            <Smartphone className='size-4' />
          </span>
          <div className='min-w-0'>
            <span className='block text-[10px] font-medium text-muted-foreground'>
              Model
            </span>
            <strong className='block text-sm font-semibold break-words'>
              {device.model ?? 'Unknown'}
            </strong>
          </div>
        </div>
        <dl className='mt-2'>
          <DetailMetric
            icon={Smartphone}
            label='Resolution'
            value={device.resolution?.replace('x', ' × ') ?? 'Unknown'}
          />
        </dl>
      </InformationGroup> */}

      <InformationGroup icon={Activity} label='Health'>
        <dl className='grid grid-cols-3 gap-2'>
          <HealthStat
            icon={Cpu}
            label='CPU'
            value={formatPercent(health?.cpu.usage_percent ?? null)}
            detail={
              formatCpuFrequency(health?.cpu.max_frequency_hz ?? null) ??
              'Current usage'
            }
            featured={health?.cpu.usage_percent != null}
          />
          <HealthStat
            icon={MemoryStick}
            label='Memory'
            value={memory.value}
            detail={memory.detail}
          />
          <HealthStat
            icon={BatteryIcon}
            label='Battery'
            value={formatPercent(health?.battery.level_percent ?? null)}
            detail={chargingState}
            featured={health?.battery.level_percent != null}
          />
        </dl>

        <dl className='mt-2 grid grid-cols-2 gap-2'>
          <DetailMetric
            icon={HardDrive}
            label='Storage'
            value={`${storage.value} · ${storage.detail}`}
          />
          <DetailMetric
            icon={Clock3}
            label='Uptime'
            value={formatUptime(health?.uptime_seconds ?? null)}
          />
        </dl>

        <div className='mt-2 flex min-h-12 items-center justify-between gap-3 rounded-md bg-background/70 px-3 py-2.5'>
          <div className='flex min-w-0 items-center gap-2'>
            <Thermometer className='size-4 shrink-0 text-emerald-500 dark:text-emerald-400' />
            <span className='text-xs font-medium'>Temperatures</span>
          </div>
          <span className='min-w-0 text-right text-[10px] font-medium break-words text-muted-foreground'>
            Battery {formatTemperature(health?.battery.temperature_c ?? null)}
          </span>
        </div>

        <p className='pt-2 text-right text-[10px] text-muted-foreground'>
          {freshness ?? 'Waiting for health data'}
        </p>
      </InformationGroup>
    </div>
  )
}
