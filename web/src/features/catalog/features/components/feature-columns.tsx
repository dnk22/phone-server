import { type ColumnDef } from '@tanstack/react-table'
import { Button } from '@/components/ui/button'
import { DataTableColumnHeader } from '@/components/data-table/ui/column-header'
import { LongText } from '@/components/long-text'
import { type FeatureListItem } from '../types/feature.types'
import { FeatureRowActions } from './feature-row-actions'
import { FeatureStatusBadge } from './feature-status-badge'

export function getFeatureColumns(
  onShowPermissions: (feature: FeatureListItem) => void
): ColumnDef<FeatureListItem>[] {
  return [
    {
      accessorKey: 'name',
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title='Tính năng' />
      ),
      cell: ({ row }) => (
        <div>
          <LongText className='max-w-56 font-medium'>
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
      accessorKey: 'product_code',
      header: 'Sản phẩm',
      cell: ({ row }) => (
        <div>
          <p className='font-medium'>{row.original.product_name}</p>
          <p className='text-xs text-muted-foreground'>
            {row.original.product_code}
          </p>
        </div>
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
      id: 'permissionCount',
      accessorKey: 'permission_count',
      header: 'Số quyền',
      cell: ({ row }) => (
        <Button
          variant='link'
          className='h-auto px-0'
          onClick={() => onShowPermissions(row.original)}
        >
          {row.original.permission_count}
        </Button>
      ),
      enableSorting: false,
    },
    {
      id: 'status',
      accessorFn: (row) => (row.is_active ? 'active' : 'inactive'),
      header: 'Trạng thái',
      cell: ({ row }) => <FeatureStatusBadge active={row.original.is_active} />,
      enableSorting: false,
    },
    {
      id: 'actions',
      header: 'Thao tác',
      cell: FeatureRowActions,
      enableHiding: false,
      enableSorting: false,
    },
  ]
}
