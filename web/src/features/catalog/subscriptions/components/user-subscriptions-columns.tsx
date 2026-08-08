import { type ColumnDef } from '@tanstack/react-table'
import { Badge } from '@/components/ui/badge'
import { type UserSubscription } from '../types/subscription.types'
import { formatSubscriptionDate } from '../utils/subscription-utils'
import { SubscriptionActions } from './subscription-actions'
import { SubscriptionStatusBadge } from './subscription-status-badge'

export function getUserSubscriptionsColumns(
  userId: string
): ColumnDef<UserSubscription>[] {
  return [
    {
      accessorKey: 'product_name',
      header: 'Sản phẩm',
      cell: ({ row }) => (
        <span className='font-medium'>{row.original.product_name}</span>
      ),
    },
    {
      accessorKey: 'plan_name',
      header: 'Gói',
      cell: ({ row }) => (
        <div>
          <p>{row.original.plan_name}</p>
          <Badge variant='outline'>
            {row.original.is_paid ? 'Trả phí' : 'Miễn phí'}
          </Badge>
        </div>
      ),
    },
    {
      accessorKey: 'status',
      header: 'Trạng thái',
      cell: ({ row }) => (
        <SubscriptionStatusBadge status={row.original.status} />
      ),
    },
    {
      accessorKey: 'starts_at',
      header: 'Bắt đầu',
      cell: ({ row }) => formatSubscriptionDate(row.original.starts_at),
    },
    {
      accessorKey: 'expires_at',
      header: 'Hết hạn',
      cell: ({ row }) => formatSubscriptionDate(row.original.expires_at),
    },
    {
      accessorKey: 'auto_renew',
      header: 'Tự động gia hạn',
      cell: ({ row }) => (
        <Badge variant={row.original.auto_renew ? 'default' : 'secondary'}>
          {row.original.auto_renew ? 'Có' : 'Không'}
        </Badge>
      ),
    },
    {
      id: 'actions',
      header: 'Thao tác',
      cell: ({ row }) => (
        <SubscriptionActions subscription={row.original} userId={userId} />
      ),
      enableHiding: false,
    },
  ]
}
