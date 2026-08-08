import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'

export function PlanDetailSkeleton() {
  return (
    <Card className='border-none shadow-none'>
      <CardHeader>
        <Skeleton className='h-6 w-44' />
      </CardHeader>
      <CardContent className='space-y-2'>
        {Array.from({ length: 10 }).map((_, index) => (
          <Skeleton key={index} className='h-10 w-full' />
        ))}
      </CardContent>
    </Card>
  )
}
