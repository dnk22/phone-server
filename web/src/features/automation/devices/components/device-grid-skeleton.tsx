import { Card } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { DEVICE_GRID_SKELETON_COUNT } from '../constants/device.constants'

export function DeviceGridSkeleton() {
  return (
    <div className='grid gap-4 xl:grid-cols-2'>
      {Array.from({ length: DEVICE_GRID_SKELETON_COUNT }).map((_, index) => (
        <Card key={index} className='gap-0 overflow-hidden py-0'>
          <div className='flex h-14 items-center justify-between border-b px-4'>
            <div className='space-y-1.5'>
              <Skeleton className='h-4 w-28' />
              <Skeleton className='h-3 w-20' />
            </div>
            <Skeleton className='h-6 w-16' />
          </div>
          <div className='grid h-[23rem] grid-cols-2'>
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
