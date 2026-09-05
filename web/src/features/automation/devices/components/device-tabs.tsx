import { Info, ScrollText } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { DEVICE_TAB_TRIGGER_CLASS } from '../constants/device-tabs.constants'
import { type DeviceTabsProps } from '../types/device-component.types'
import { DeviceInformation } from './device-information'
import { DeviceLog } from './device-log'

export function DeviceTabs({ device, className }: DeviceTabsProps) {
  return (
    <Tabs
      defaultValue='information'
      className={cn('min-h-0 min-w-0 gap-0', className)}
    >
      <TabsList className='mx-3 mt-3 grid h-10 w-auto shrink-0 grid-cols-2 rounded-md bg-muted/50 p-1'>
        <TabsTrigger value='information' className={DEVICE_TAB_TRIGGER_CLASS}>
          <Info className='size-3.5' />
          Information
        </TabsTrigger>
        <TabsTrigger value='log' className={DEVICE_TAB_TRIGGER_CLASS}>
          <ScrollText className='size-3.5' />
          Log
        </TabsTrigger>
      </TabsList>
      <TabsContent
        value='information'
        className='mt-0 min-h-0 overflow-y-auto p-3'
      >
        <DeviceInformation device={device} />
      </TabsContent>
      <TabsContent value='log' className='mt-0 min-h-0 overflow-y-auto p-3'>
        <DeviceLog />
      </TabsContent>
    </Tabs>
  )
}
