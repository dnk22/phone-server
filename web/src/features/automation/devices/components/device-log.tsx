import { ScrollText } from 'lucide-react'

export function DeviceLog() {
  return (
    <div className='flex min-h-64 flex-col items-center justify-center px-6 py-8 text-center'>
      <ScrollText className='mb-2 size-6 text-muted-foreground' />
      <p className='text-sm font-medium'>No device events yet</p>
      <p className='mt-1 text-xs text-muted-foreground'>
        User-facing device history is not available for this device.
      </p>
    </div>
  )
}
