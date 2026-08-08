import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { type SubscriptionUserSummary } from '../types/subscription.types'

function Row({ label, value }: { label: string; value: string | null }) {
  return (
    <div className='grid grid-cols-3 gap-4 p-4'>
      <span className='text-sm font-medium'>{label}</span>
      <span className='col-span-2 text-sm text-muted-foreground'>
        {value || '—'}
      </span>
    </div>
  )
}

export function SubscriptionUserSummaryCard({
  user,
}: {
  user: SubscriptionUserSummary
}) {
  return (
    <Card className='border-none shadow-none'>
      <CardHeader>
        <CardTitle>Thông tin người dùng</CardTitle>
      </CardHeader>
      <CardContent>
        <div className='divide-y border'>
          <Row label='Họ tên' value={user.full_name} />
          <Row label='Username' value={user.username} />
          <Row label='Email' value={user.email} />
        </div>
      </CardContent>
    </Card>
  )
}
