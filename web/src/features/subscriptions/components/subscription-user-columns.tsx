import { Link } from '@tanstack/react-router'
import { type ColumnDef } from '@tanstack/react-table'
import { Eye } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { DataTableColumnHeader } from '@/components/data-table/ui/column-header'
import { type SubscriptionUserListItem } from '../types/subscription.types'

export const subscriptionUserColumns: ColumnDef<SubscriptionUserListItem>[] = [
  {
    id: 'user',
    accessorFn: (row) => row.full_name ?? row.username ?? row.email,
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title='Người dùng' />
    ),
    cell: ({ row }) => (
      <div>
        <p className='font-medium'>
          {row.original.full_name ??
            row.original.username ??
            'Chưa cập nhật tên'}
        </p>
        {row.original.username ? (
          <p className='text-xs text-muted-foreground'>
            @{row.original.username}
          </p>
        ) : null}
      </div>
    ),
    enableHiding: false,
  },
  {
    accessorKey: 'email',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title='Email' />
    ),
  },
  {
    accessorKey: 'product_count',
    header: 'Số sản phẩm đang dùng',
    enableSorting: false,
  },
  {
    accessorKey: 'active_subscription_count',
    header: 'Đang hoạt động',
    enableSorting: false,
  },
  {
    accessorKey: 'paid_subscription_count',
    header: 'Trả phí',
    enableSorting: false,
  },
  {
    id: 'actions',
    header: 'Thao tác',
    enableHiding: false,
    enableSorting: false,
    cell: ({ row }) => (
      <Button variant='ghost' size='sm' asChild>
        <Link
          to='/admin/subscriptions/users/$userId'
          params={{ userId: row.original.user_id }}
        >
          <Eye size={16} />
          Xem chi tiết
        </Link>
      </Button>
    ),
  },
]
