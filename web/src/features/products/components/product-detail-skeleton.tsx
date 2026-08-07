import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'

export function ProductDetailSkeleton() {
  return (
    <Card className='border-none shadow-none'>
      <CardHeader>
        <Skeleton className='h-6 w-44' />
      </CardHeader>
      <CardContent className='space-y-3'>
        {Array.from({ length: 7 }).map((_, index) => (
          <Skeleton key={index} className='h-10 w-full' />
        ))}
      </CardContent>
    </Card>
  )
}
