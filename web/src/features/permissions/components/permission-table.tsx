import { DataTable } from '@/components/data-table'
import { usePermissionsTable } from '../hooks/use-permissions-table'
import { type PermissionFilters } from '../schemas/permission-filters-schema'
import { type PageMeta, type Permission } from '../types/permission.types'
import { permissionColumns } from './permission-columns'

type PermissionTableProps = {
  data: Permission[]
  meta?: PageMeta
  search: PermissionFilters
  productOptions: Array<{ label: string; value: string }>
  navigate: (opts: {
    search:
      | Record<string, unknown>
      | ((prev: Record<string, unknown>) => Record<string, unknown>)
    replace?: boolean
  }) => void
  isLoading?: boolean
  isError?: boolean
}

export function PermissionTable({
  data,
  meta,
  search,
  productOptions,
  navigate,
  isLoading = false,
  isError = false,
}: PermissionTableProps) {
  const { state, onStateChange, paginationConfig } = usePermissionsTable({
    meta,
    search,
    navigate,
  })
  const filters = [
    ...(productOptions.length
      ? [
          {
            columnId: 'product',
            title: 'Sản phẩm',
            options: productOptions,
          },
        ]
      : []),
    {
      columnId: 'status',
      title: 'Trạng thái',
      options: [
        { label: 'Đang hoạt động', value: 'active' },
        { label: 'Ngừng hoạt động', value: 'inactive' },
      ],
    },
  ]

  return (
    <DataTable
      data={data}
      columns={permissionColumns}
      state={state}
      onStateChange={onStateChange}
      tableOptions={{ manualFiltering: true }}
      toolbar={{
        searchPlaceholder: 'Tìm quyền...',
        searchKey: 'name',
        filters,
      }}
      pagination={paginationConfig}
      bulkActions={{ enabled: false }}
      isLoading={isLoading}
      isError={isError}
      errorMessage='Không thể tải danh sách quyền.'
      emptyMessage='Không tìm thấy quyền.'
    />
  )
}
