import { Skeleton } from '@/components/ui/skeleton'

export function FeatureDetailSkeleton() {
  return (
    <div className='space-y-3 border p-4'>
      {Array.from({ length: 6 }).map((_, index) => (
        <Skeleton key={index} className='h-9 w-full' />
      ))}
    </div>
  )
}
