import { useMemo, useState } from 'react'
import { DataTable } from '@/components/data-table'
import { useMenuGroupsTable } from '../hooks/use-menu-groups-table'
import { type MenuGroupFilters } from '../schemas/menu-group-filters-schema'
import {
  type MenuGroupListItem,
  type PageMeta,
} from '../types/menu-group.types'
import { getMenuGroupColumns } from './menu-group-columns'
import { MenuGroupDeleteDialog } from './menu-group-delete-dialog'

type Navigate = (opts: {
  search:
    | Record<string, unknown>
    | ((prev: Record<string, unknown>) => Record<string, unknown>)
  replace?: boolean
}) => void
export function MenuGroupTable({
  data,
  meta,
  search,
  navigate,
  isLoading,
  isError,
}: {
  data: MenuGroupListItem[]
  meta?: PageMeta
  search: MenuGroupFilters
  navigate: Navigate
  isLoading?: boolean
  isError?: boolean
}) {
  const [deleteGroup, setDeleteGroup] = useState<MenuGroupListItem | null>(null)
  const columns = useMemo(() => getMenuGroupColumns(setDeleteGroup), [])
  const { state, onStateChange, paginationConfig } = useMenuGroupsTable({
    meta,
    search,
    navigate,
  })
  return (
    <>
      <DataTable
        data={data}
        columns={columns}
        state={state}
        onStateChange={onStateChange}
        tableOptions={{ manualFiltering: true }}
        toolbar={{
          searchKey: 'group_name',
          searchPlaceholder: 'Tìm nhóm menu...',
        }}
        pagination={paginationConfig}
        bulkActions={{ enabled: false }}
        isLoading={isLoading}
        isError={isError}
        emptyMessage='Không tìm thấy nhóm menu.'
        errorMessage='Không thể tải danh sách nhóm menu.'
      />
      <MenuGroupDeleteDialog
        group={deleteGroup}
        onOpenChange={(open) => {
          if (!open) setDeleteGroup(null)
        }}
      />
    </>
  )
}
