import { cn } from '@/lib/utils'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { type AutomationDevice } from '../types/device.types'
import { DeviceInformation } from './device-information'
import { DeviceLog } from './device-log'

type DeviceTabsProps = {
  device: AutomationDevice
  className?: string
}

const TAB_TRIGGER_CLASS =
  'h-11 rounded-none border-x-0 border-t-0 border-b-2 border-transparent px-3 text-xs font-semibold data-[state=active]:border-primary data-[state=active]:bg-muted/30 data-[state=active]:shadow-none'

export function DeviceTabs({ device, className }: DeviceTabsProps) {
  return (
    <Tabs
      defaultValue='information'
      className={cn('min-h-0 min-w-0 gap-0', className)}
    >
      <TabsList className='grid h-11 w-full shrink-0 grid-cols-2 rounded-none border-b bg-transparent p-0'>
        <TabsTrigger
          value='information'
          className={TAB_TRIGGER_CLASS}
        >
          Information
        </TabsTrigger>
        <TabsTrigger
          value='log'
          className={TAB_TRIGGER_CLASS}
        >
          Log
        </TabsTrigger>
      </TabsList>
      <TabsContent
        value='information'
        className='mt-0 min-h-0 overflow-y-auto'
      >
        <DeviceInformation device={device} />
      </TabsContent>
      <TabsContent value='log' className='mt-0 min-h-0 overflow-y-auto'>
        <DeviceLog />
      </TabsContent>
    </Tabs>
  )
}
