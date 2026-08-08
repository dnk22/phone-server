import { type ColumnDef } from '@tanstack/react-table'
import { CornerDownRight } from 'lucide-react'
import { DataTableColumnHeader } from '@/components/data-table/ui/column-header'
import { type MenuListItem, type MenuTableRow } from '../types/menu.types'
import { MenuRowActions } from './menu-row-actions'
import { MenuStatusBadges } from './menu-status-badges'

const menuOf = (row: MenuTableRow) => (row.kind === 'menu' ? row.menu : null)
export function getMenuColumns(
  onDelete: (menu: MenuListItem) => void
): ColumnDef<MenuTableRow>[] {
  return [
    {
      id: 'name',
      accessorFn: (row) =>
        row.kind === 'group' ? row.groupName : row.menu.name,
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title='Tên menu' />
      ),
      enableHiding: false,
      cell: ({ row }) =>
        row.original.kind === 'group' ? (
          <div className='font-semibold uppercase'>
            {row.original.groupName}
            <span className='ms-2 font-mono text-xs font-normal text-muted-foreground'>
              {row.original.groupCode}
            </span>
          </div>
        ) : (
          <div
            className={
              row.original.depth ? 'flex items-start gap-2 ps-5' : 'font-medium'
            }
          >
            {row.original.depth ? (
              <CornerDownRight className='mt-0.5 size-4 shrink-0 text-muted-foreground' />
            ) : null}
            <span>
              <span className='block'>{row.original.menu.name}</span>
              <span className='text-xs font-normal text-muted-foreground'>
                {row.original.menu.code}
              </span>
            </span>
          </div>
        ),
    },
    {
      id: 'group',
      accessorFn: (row) => menuOf(row)?.group_code ?? '',
      header: 'Nhóm',
      enableSorting: false,
      cell: ({ row }) =>
        row.original.kind === 'menu'
          ? (row.original.menu.group_name ?? 'Không thuộc nhóm')
          : null,
    },
    {
      id: 'product',
      accessorFn: (row) => menuOf(row)?.product_code ?? '',
      header: 'Sản phẩm',
      enableSorting: false,
      cell: ({ row }) =>
        row.original.kind === 'menu'
          ? (row.original.menu.product_name ?? '—')
          : null,
    },
    {
      id: 'feature',
      accessorFn: (row) => menuOf(row)?.feature_code ?? '',
      header: 'Tính năng',
      enableSorting: false,
      cell: ({ row }) =>
        row.original.kind === 'menu'
          ? (row.original.menu.feature_name ?? '—')
          : null,
    },
    {
      id: 'path',
      accessorFn: (row) => menuOf(row)?.path ?? '',
      header: 'Path',
      enableSorting: false,
      cell: ({ row }) =>
        row.original.kind === 'menu' ? (
          <span className='font-mono text-xs'>
            {row.original.menu.path ?? '—'}
          </span>
        ) : null,
    },
    {
      id: 'sortOrder',
      accessorFn: (row) => menuOf(row)?.sort_order ?? 0,
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title='Thứ tự' />
      ),
      cell: ({ row }) =>
        row.original.kind === 'menu' ? row.original.menu.sort_order : null,
    },
    {
      id: 'status',
      accessorFn: (row) => (menuOf(row)?.is_active ? 'active' : 'inactive'),
      header: 'Trạng thái',
      enableSorting: false,
      cell: ({ row }) =>
        row.original.kind === 'menu' ? (
          <MenuStatusBadges
            active={row.original.menu.is_active}
            visible={row.original.menu.is_visible}
          />
        ) : null,
    },
    {
      id: 'visibility',
      accessorFn: (row) => (menuOf(row)?.is_visible ? 'visible' : 'hidden'),
      header: 'Hiển thị',
      enableSorting: false,
      enableHiding: true,
      cell: () => null,
    },
    {
      id: 'actions',
      header: 'Thao tác',
      enableHiding: false,
      enableSorting: false,
      cell: ({ row }) =>
        row.original.kind === 'menu' ? (
          <MenuRowActions menu={row.original.menu} onDelete={onDelete} />
        ) : null,
    },
  ]
}
