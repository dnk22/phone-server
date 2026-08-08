import { type ColumnDef } from '@tanstack/react-table'
import { Badge } from '@/components/ui/badge'
import { type UserProductSubscription } from '../../../../api/users.types'
import {
  formatSubscriptionDate,
  formatSubscriptionStatus,
  getSubscriptionPlanName,
  getSubscriptionProductCode,
  getSubscriptionProductName,
} from './user-products-table.utils'

export const userProductsColumns: ColumnDef<UserProductSubscription>[] = [
  {
    id: 'product_name',
    header: 'Sản phẩm',
    cell: ({ row }) => getSubscriptionProductName(row.original),
  },
  {
    id: 'product_code',
    header: 'Mã sản phẩm',
    cell: ({ row }) => getSubscriptionProductCode(row.original),
  },
  {
    id: 'plan_name',
    header: 'Gói hiện tại',
    cell: ({ row }) => getSubscriptionPlanName(row.original),
  },
  {
    accessorKey: 'status',
    header: 'Trạng thái subscription',
    cell: ({ row }) => (
      <Badge variant='outline' className='capitalize'>
        {formatSubscriptionStatus(row.original.status)}
      </Badge>
    ),
  },
  {
    accessorKey: 'starts_at',
    header: 'Ngày bắt đầu',
    cell: ({ row }) => formatSubscriptionDate(row.original.starts_at),
  },
  {
    accessorKey: 'expires_at',
    header: 'Ngày hết hạn',
    cell: ({ row }) => formatSubscriptionDate(row.original.expires_at),
  },
]
