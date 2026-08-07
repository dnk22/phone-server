import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'

export function PermissionDetailSkeleton() {
  return (
    <Card className='border-none shadow-none'>
      <CardHeader>
        <Skeleton className='h-6 w-40' />
      </CardHeader>
      <CardContent className='space-y-3'>
        {Array.from({ length: 8 }).map((_, index) => (
          <Skeleton key={index} className='h-10 w-full' />
        ))}
      </CardContent>
    </Card>
  )
}
