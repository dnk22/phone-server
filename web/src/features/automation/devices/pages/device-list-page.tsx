import { MonitorSmartphone, RefreshCw, Search } from 'lucide-react'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Main } from '@/components/layout/Main'
import { DeviceCard } from '../components/device-card'
import { DeviceFocusDialog } from '../components/device-focus-dialog'
import { DeviceGridSkeleton } from '../components/device-grid-skeleton'
import { MobileDeviceList } from '../components/mobile-device-list'
import { useDeviceList } from '../hooks/use-device-list'

export function AutomationDeviceListPage() {
  const {
    devicesQuery,
    devices,
    filteredDevices,
    focusedDevice,
    focusedDeviceId,
    isDesktopLayout,
    search,
    setSearch,
    focusDevice,
  } = useDeviceList()

  const liveDeviceCount = devices.length

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <div className='flex flex-wrap items-end justify-between gap-3'>
        <div>
          <h2 className='text-2xl font-bold tracking-tight'>
            Screen Streaming
          </h2>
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
            Connect an authorized USB device or wait for a Device Agent
            handshake.
          </p>
        </div>
      ) : null}

      {!devicesQuery.isLoading &&
      !devicesQuery.isError &&
      filteredDevices.length ? (
        isDesktopLayout ? (
          <div className='grid gap-4 xl:grid-cols-2'>
            {filteredDevices.map((device) => (
              <DeviceCard
                key={device.device_id}
                device={device}
                expanded={focusedDeviceId === device.device_id}
                onExpandedChange={(expanded) =>
                  focusDevice(expanded ? device.device_id : null)
                }
              />
            ))}
          </div>
        ) : (
          <MobileDeviceList
            devices={filteredDevices}
            onSelect={(item) => focusDevice(item.device_id)}
          />
        )
      ) : null}

      {!isDesktopLayout ? (
        <DeviceFocusDialog
          device={focusedDevice}
          onClose={() => focusDevice(null)}
        />
      ) : null}
    </Main>
  )
}
