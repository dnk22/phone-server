import { useMemo, useState } from 'react'
import { DataTable } from '@/components/data-table'
import { useMenusTable } from '../hooks/use-menus-table'
import { type MenuFilters } from '../schemas/menu-filters-schema'
import { type MenuListItem, type PageMeta } from '../types/menu.types'
import { groupMenusForTable } from '../utils/menu-utils'
import { getMenuColumns } from './menu-columns'
import { MenuDeleteDialog } from './menu-delete-dialog'

type Navigate = (opts: {
  search:
    | Record<string, unknown>
    | ((prev: Record<string, unknown>) => Record<string, unknown>)
  replace?: boolean
}) => void
export function MenuTable({
  data,
  meta,
  search,
  navigate,
  groupOptions,
  productOptions,
  isLoading,
  isError,
}: {
  data: MenuListItem[]
  meta?: PageMeta
  search: MenuFilters
  navigate: Navigate
  groupOptions: Array<{ label: string; value: string }>
  productOptions: Array<{ label: string; value: string }>
  isLoading?: boolean
  isError?: boolean
}) {
  const [deleteMenu, setDeleteMenu] = useState<MenuListItem | null>(null)
  const columns = useMemo(() => getMenuColumns(setDeleteMenu), [])
  const rows = useMemo(() => groupMenusForTable(data), [data])
  const { state, onStateChange, paginationConfig } = useMenusTable({
    meta,
    search,
    navigate,
  })
  return (
    <>
      <DataTable
        data={rows}
        columns={columns}
        state={state}
        onStateChange={onStateChange}
        tableOptions={{
          manualFiltering: true,
          manualSorting: true,
          getRowId: (row) => row.id,
        }}
        toolbar={{
          searchKey: 'name',
          searchPlaceholder: 'Tìm menu...',
          filters: [
            { columnId: 'group', title: 'Nhóm', options: groupOptions },
            { columnId: 'product', title: 'Sản phẩm', options: productOptions },
            {
              columnId: 'status',
              title: 'Trạng thái',
              options: [
                { label: 'Hoạt động', value: 'active' },
                { label: 'Ngừng', value: 'inactive' },
              ],
            },
            {
              columnId: 'visibility',
              title: 'Hiển thị',
              options: [
                { label: 'Hiển thị', value: 'visible' },
                { label: 'Ẩn', value: 'hidden' },
              ],
            },
          ],
        }}
        pagination={paginationConfig}
        bulkActions={{ enabled: false }}
        isLoading={isLoading}
        isError={isError}
        emptyMessage='Không tìm thấy menu.'
        errorMessage='Không thể tải danh sách menu.'
      />
      <MenuDeleteDialog
        menu={deleteMenu}
        onOpenChange={(open) => {
          if (!open) setDeleteMenu(null)
        }}
      />
    </>
  )
}
