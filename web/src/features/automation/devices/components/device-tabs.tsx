import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { type AutomationDevice } from '../types/device.types'
import { DeviceInformation } from './device-information'
import { DeviceLog } from './device-log'

export function DeviceTabs({ device }: { device: AutomationDevice }) {
  return (
    <Tabs defaultValue='information' className='min-w-0'>
      <TabsList className='grid h-10 w-full grid-cols-2 rounded-none border-b bg-transparent p-0'>
        <TabsTrigger
          value='information'
          className='h-10 rounded-none border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:shadow-none'
        >
          Information
        </TabsTrigger>
        <TabsTrigger
          value='log'
          className='h-10 rounded-none border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:shadow-none'
        >
          Log
        </TabsTrigger>
      </TabsList>
      <TabsContent value='information' className='mt-2'>
        <DeviceInformation device={device} />
      </TabsContent>
      <TabsContent value='log' className='mt-2'>
        <DeviceLog />
      </TabsContent>
    </Tabs>
  )
}
