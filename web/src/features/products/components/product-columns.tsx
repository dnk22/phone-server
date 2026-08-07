import { type ColumnDef } from '@tanstack/react-table'
import { DataTableColumnHeader } from '@/components/data-table/ui/column-header'
import { LongText } from '@/components/long-text'
import { type ProductListItem } from '../types/product.types'
import { ProductBooleanBadge } from './product-boolean-badge'
import { ProductRowActions } from './product-row-actions'

export const productColumns: ColumnDef<ProductListItem>[] = [
  {
    accessorKey: 'name',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title='Tên sản phẩm' />
    ),
    cell: ({ row }) => (
      <LongText className='max-w-60 font-medium'>{row.original.name}</LongText>
    ),
    enableHiding: false,
  },
  {
    accessorKey: 'code',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title='Code' />
    ),
    cell: ({ row }) => <span className='text-nowrap'>{row.original.code}</span>,
    enableSorting: false,
  },
  {
    id: 'status',
    accessorFn: (row) => (row.is_active ? 'active' : 'inactive'),
    header: 'Trạng thái',
    cell: ({ row }) => (
      <ProductBooleanBadge
        value={row.original.is_active}
        enabledLabel='Đang hoạt động'
        disabledLabel='Ngừng hoạt động'
      />
    ),
    enableSorting: false,
  },
  {
    id: 'registration',
    accessorFn: (row) => (row.is_registration_enabled ? 'enabled' : 'disabled'),
    header: 'Cho phép đăng ký',
    cell: ({ row }) => (
      <ProductBooleanBadge
        value={row.original.is_registration_enabled}
        enabledLabel='Cho phép'
        disabledLabel='Không cho phép'
      />
    ),
    enableSorting: false,
  },
  {
    id: 'sortOrder',
    accessorKey: 'sort_order',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title='Thứ tự' />
    ),
    cell: ({ row }) => row.original.sort_order,
  },
  {
    id: 'updatedAt',
    header: 'Cập nhật',
    cell: () => <span className='text-muted-foreground'>—</span>,
    enableSorting: false,
  },
  {
    id: 'actions',
    header: 'Thao tác',
    cell: ProductRowActions,
    enableHiding: false,
    enableSorting: false,
  },
]
