import { DataTable } from '@/components/data-table'
import { useProductsTable } from '../hooks/use-products-table'
import { type ProductFilters } from '../schemas/product-filters-schema'
import { type PageMeta, type ProductListItem } from '../types/product.types'
import { productColumns } from './product-columns'

type ProductTableProps = {
  data: ProductListItem[]
  meta?: PageMeta
  search: ProductFilters
  navigate: (opts: {
    search:
      | Record<string, unknown>
      | ((prev: Record<string, unknown>) => Record<string, unknown>)
    replace?: boolean
  }) => void
  isLoading?: boolean
  isError?: boolean
}

export function ProductTable({
  data,
  meta,
  search,
  navigate,
  isLoading = false,
  isError = false,
}: ProductTableProps) {
  const { state, onStateChange, paginationConfig } = useProductsTable({
    meta,
    search,
    navigate,
  })

  return (
    <DataTable
      data={data}
      columns={productColumns}
      state={state}
      onStateChange={onStateChange}
      tableOptions={{
        manualFiltering: true,
        manualSorting: true,
      }}
      toolbar={{
        searchPlaceholder: 'Tìm sản phẩm...',
        searchKey: 'name',
        filters: [
          {
            columnId: 'status',
            title: 'Trạng thái',
            options: [
              { label: 'Đang hoạt động', value: 'active' },
              { label: 'Ngừng hoạt động', value: 'inactive' },
            ],
          },
          {
            columnId: 'registration',
            title: 'Đăng ký',
            options: [
              { label: 'Cho phép', value: 'enabled' },
              { label: 'Không cho phép', value: 'disabled' },
            ],
          },
        ],
      }}
      pagination={paginationConfig}
      bulkActions={{ enabled: false }}
      isLoading={isLoading}
      isError={isError}
      errorMessage='Không thể tải danh sách sản phẩm.'
      emptyMessage='Không tìm thấy sản phẩm.'
    />
  )
}
