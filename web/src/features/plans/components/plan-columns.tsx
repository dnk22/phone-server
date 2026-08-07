import { type ColumnDef } from '@tanstack/react-table'
import { DataTableColumnHeader } from '@/components/data-table/ui/column-header'
import { LongText } from '@/components/long-text'
import { type PlanListItem } from '../types/plan.types'
import { formatPlanPrice } from '../utils/plan-utils'
import { PlanRowActions } from './plan-row-actions'
import { PlanStatusBadge } from './plan-status-badge'

export const planColumns: ColumnDef<PlanListItem>[] = [
  {
    accessorKey: 'name',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title='Tên gói' />
    ),
    cell: ({ row }) => (
      <div>
        <LongText className='max-w-60 font-medium'>
          {row.original.name}
        </LongText>
        <span className='text-xs text-muted-foreground'>
          {row.original.code}
        </span>
      </div>
    ),
    enableHiding: false,
  },
  {
    id: 'product',
    accessorKey: 'product_name',
    header: 'Sản phẩm',
    enableSorting: false,
  },
  {
    id: 'price',
    accessorKey: 'price_amount',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title='Giá' />
    ),
    cell: ({ row }) =>
      formatPlanPrice(row.original.price_amount, row.original.currency),
  },
  {
    id: 'default',
    accessorFn: (row) => (row.is_default ? 'yes' : 'no'),
    header: 'Mặc định',
    enableSorting: false,
    cell: ({ row }) => (
      <PlanStatusBadge
        value={row.original.is_default}
        trueLabel='Mặc định'
        falseLabel='Không'
      />
    ),
  },
  {
    id: 'paid',
    accessorFn: (row) => (row.is_paid ? 'yes' : 'no'),
    header: 'Trả phí',
    enableSorting: false,
    cell: ({ row }) => (
      <PlanStatusBadge
        value={row.original.is_paid}
        trueLabel='Có'
        falseLabel='Miễn phí'
      />
    ),
  },
  {
    id: 'permissions',
    header: 'Quyền',
    enableSorting: false,
    cell: ({ row }) => (
      <span className='text-sm text-muted-foreground'>
        {row.original.permissions.length
          ? row.original.permissions
              .map((permission) => permission.name)
              .join(', ')
          : 'Chưa gán'}
      </span>
    ),
  },
  {
    id: 'status',
    accessorFn: (row) => (row.is_active ? 'yes' : 'no'),
    header: 'Trạng thái',
    enableSorting: false,
    cell: ({ row }) => (
      <PlanStatusBadge
        value={row.original.is_active}
        trueLabel='Hoạt động'
        falseLabel='Ngừng'
      />
    ),
  },
  {
    id: 'sortOrder',
    accessorKey: 'sort_order',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title='Thứ tự' />
    ),
  },
  {
    id: 'actions',
    header: 'Thao tác',
    cell: PlanRowActions,
    enableHiding: false,
    enableSorting: false,
  },
]
