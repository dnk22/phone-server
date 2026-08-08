import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'

export function SubscriptionDetailSkeleton() {
  return (
    <Card className='border-none shadow-none'>
      <CardContent className='space-y-3 pt-6'>
        {Array.from({ length: 6 }).map((_, index) => (
          <Skeleton key={index} className='h-10 w-full' />
        ))}
      </CardContent>
    </Card>
  )
}
