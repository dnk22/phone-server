import { type ColumnDef } from '@tanstack/react-table'
import { type MenuGroupListItem } from '../types/menu-group.types'
import { MenuGroupRowActions } from './menu-group-row-actions'

export function getMenuGroupColumns(
  onDelete: (group: MenuGroupListItem) => void
): ColumnDef<MenuGroupListItem>[] {
  return [
    {
      accessorKey: 'group_code',
      header: 'Mã nhóm',
      enableSorting: false,
      cell: ({ row }) => (
        <span className='font-mono text-xs'>{row.original.group_code}</span>
      ),
    },
    {
      accessorKey: 'group_name',
      header: 'Tên nhóm',
      enableHiding: false,
      enableSorting: false,
      cell: ({ row }) => (
        <span className='font-medium'>{row.original.group_name}</span>
      ),
    },
    {
      id: 'actions',
      header: 'Thao tác',
      enableHiding: false,
      enableSorting: false,
      cell: (context) => (
        <MenuGroupRowActions {...context} onDelete={onDelete} />
      ),
    },
  ]
}
