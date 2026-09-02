import { useMemo, useState } from 'react'
import { MonitorSmartphone, RefreshCw, Search } from 'lucide-react'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { Main } from '@/components/layout/Main'
import { DeviceCard } from '../components/device-card'
import { DeviceFocusDialog } from '../components/device-focus-dialog'
import { MobileDeviceList } from '../components/mobile-device-list'
import { useAutomationDevices } from '../hooks/use-automation-devices'
import { useMediaQuery } from '../hooks/use-media-query'
import { type AutomationDevice } from '../types/device.types'

const EMPTY_DEVICES: AutomationDevice[] = []

function DeviceGridSkeleton() {
  return (
    <div className='grid gap-4 md:grid-cols-1 lg:grid-cols-2 2xl:grid-cols-3'>
      {Array.from({ length: 3 }).map((_, index) => (
        <Card key={index} className='gap-0 overflow-hidden py-0'>
          <div className='flex h-14 items-center justify-between border-b px-4'>
            <div className='space-y-1.5'>
              <Skeleton className='h-4 w-28' />
              <Skeleton className='h-3 w-20' />
            </div>
            <Skeleton className='h-6 w-16' />
          </div>
          <div className='grid min-h-64 grid-cols-2'>
            <Skeleton className='h-full rounded-none bg-neutral-900' />
            <div className='space-y-3 p-4'>
              <Skeleton className='h-8 w-full' />
              <Skeleton className='h-3 w-full' />
              <Skeleton className='h-3 w-4/5' />
              <Skeleton className='h-3 w-full' />
            </div>
          </div>
        </Card>
      ))}
    </div>
  )
}

export function AutomationDeviceListPage() {
  const devicesQuery = useAutomationDevices()
  const isDesktopLayout = useMediaQuery('(min-width: 768px)')
  const [search, setSearch] = useState('')
  const [focusedDeviceId, setFocusedDeviceId] = useState<string | null>(null)

  const devices = devicesQuery.data?.items ?? EMPTY_DEVICES
  const focusedDevice = focusedDeviceId
    ? (devices.find((device) => device.device_id === focusedDeviceId) ?? null)
    : null
  const filteredDevices = useMemo(() => {
    const normalizedSearch = search.trim().toLocaleLowerCase()
    return devices.filter((device) => {
      const matchesSearch =
        !normalizedSearch ||
        device.name.toLocaleLowerCase().includes(normalizedSearch) ||
        device.model?.toLocaleLowerCase().includes(normalizedSearch)
      return matchesSearch
    })
  }, [devices, search])

  const liveDeviceCount = devices.length

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <div className='flex flex-wrap items-end justify-between gap-3'>
        <div>
          <h2 className='text-2xl font-bold tracking-tight'>Devices</h2>
          <p className='mt-1 text-sm text-muted-foreground'>
            {liveDeviceCount} connected
          </p>
        </div>
        <Button
          type='button'
          size='icon'
          variant='outline'
          disabled={devicesQuery.isFetching}
          title='Refresh devices'
          onClick={() => void devicesQuery.refetch()}
        >
          <RefreshCw
            className={devicesQuery.isFetching ? 'animate-spin' : undefined}
          />
          <span className='sr-only'>Refresh devices</span>
        </Button>
      </div>

      <div className='flex flex-col gap-2 sm:flex-row'>
        <div className='relative min-w-0 flex-1 sm:max-w-sm'>
          <Search className='pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground' />
          <Input
            value={search}
            className='pl-9'
            placeholder='Search by name or model'
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>
      </div>

      {devicesQuery.isLoading ? <DeviceGridSkeleton /> : null}

      {devicesQuery.isError ? (
        <Alert variant='destructive'>
          <MonitorSmartphone />
          <AlertTitle>Unable to load devices</AlertTitle>
          <AlertDescription>
            Check the Automation service connection, then refresh the page.
          </AlertDescription>
        </Alert>
      ) : null}

      {!devicesQuery.isLoading &&
      !devicesQuery.isError &&
      !filteredDevices.length ? (
        <div className='flex min-h-52 flex-col items-center justify-center border-y px-4 text-center'>
          <MonitorSmartphone className='mb-3 size-8 text-muted-foreground' />
          <p className='font-medium'>No devices found</p>
          <p className='mt-1 text-sm text-muted-foreground'>
            Connect an authorized USB device or wait for a Device Agent handshake.
          </p>
        </div>
      ) : null}

      {!devicesQuery.isLoading &&
      !devicesQuery.isError &&
      filteredDevices.length ? (
        isDesktopLayout ? (
          <div className='grid gap-4 md:grid-cols-1 lg:grid-cols-2 2xl:grid-cols-3'>
            {filteredDevices.map((device) => (
              <DeviceCard
                key={device.device_id}
                device={device}
                expanded={focusedDeviceId === device.device_id}
                onExpandedChange={(expanded) =>
                  setFocusedDeviceId(expanded ? device.device_id : null)
                }
              />
            ))}
          </div>
        ) : (
          <MobileDeviceList
            devices={filteredDevices}
            onSelect={(item) => setFocusedDeviceId(item.device_id)}
          />
        )
      ) : null}

      {!isDesktopLayout ? (
        <DeviceFocusDialog
          device={focusedDevice}
          onClose={() => setFocusedDeviceId(null)}
        />
      ) : null}
    </Main>
  )
}
