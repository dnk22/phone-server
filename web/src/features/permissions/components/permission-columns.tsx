import { type ColumnDef } from '@tanstack/react-table'
import { LongText } from '@/components/long-text'
import { type Permission } from '../types/permission.types'
import { formatPermissionDate } from '../utils/permission-utils'
import { PermissionRowActions } from './permission-row-actions'
import { PermissionStatusBadge } from './permission-status-badge'

export const permissionColumns: ColumnDef<Permission>[] = [
  {
    accessorKey: 'name',
    header: 'Tên quyền',
    cell: ({ row }) => (
      <LongText className='max-w-56 font-medium'>{row.original.name}</LongText>
    ),
    enableHiding: false,
    enableSorting: false,
  },
  {
    accessorKey: 'code',
    header: 'Code',
    cell: ({ row }) => <span className='text-nowrap'>{row.original.code}</span>,
    enableSorting: false,
  },
  {
    id: 'product',
    accessorFn: (row) => row.product_id,
    header: 'Sản phẩm',
    cell: ({ row }) => (
      <div className='min-w-36'>
        <div className='text-sm font-medium'>{row.original.product.name}</div>
        <div className='text-xs text-muted-foreground'>
          {row.original.product.code}
        </div>
      </div>
    ),
    enableSorting: false,
  },
  {
    id: 'status',
    accessorFn: (row) => (row.is_active ? 'active' : 'inactive'),
    header: 'Trạng thái',
    cell: ({ row }) => (
      <PermissionStatusBadge active={row.original.is_active} />
    ),
    enableSorting: false,
  },
  {
    accessorKey: 'description',
    header: 'Mô tả',
    cell: ({ row }) => (
      <LongText className='max-w-72'>
        {row.original.description || '—'}
      </LongText>
    ),
    enableSorting: false,
  },
  {
    accessorKey: 'updated_at',
    header: 'Cập nhật',
    cell: ({ row }) => formatPermissionDate(row.original.updated_at),
    enableSorting: false,
  },
  {
    id: 'actions',
    header: 'Thao tác',
    cell: PermissionRowActions,
    enableHiding: false,
    enableSorting: false,
  },
]
