import { DataTable } from '@/components/data-table'
import { usePlansTable } from '../hooks/use-plans-table'
import { type PlanFilters } from '../schemas/plan-filters-schema'
import { type PageMeta, type PlanListItem } from '../types/plan.types'
import { planColumns } from './plan-columns'

type Option = { label: string; value: string }
type Props = {
  data: PlanListItem[]
  meta?: PageMeta
  search: PlanFilters
  navigate: (opts: {
    search:
      | Record<string, unknown>
      | ((prev: Record<string, unknown>) => Record<string, unknown>)
    replace?: boolean
  }) => void
  productOptions: Option[]
  isLoading?: boolean
  isError?: boolean
}

export function PlanTable({
  data,
  meta,
  search,
  navigate,
  productOptions,
  isLoading,
  isError,
}: Props) {
  const { state, onStateChange, paginationConfig } = usePlansTable({
    meta,
    search,
    navigate,
  })
  return (
    <DataTable
      data={data}
      columns={planColumns}
      state={state}
      onStateChange={onStateChange}
      tableOptions={{ manualFiltering: true, manualSorting: true }}
      toolbar={{
        searchPlaceholder: 'Tìm gói...',
        searchKey: 'name',
        filters: [
          { columnId: 'product', title: 'Sản phẩm', options: productOptions },
          {
            columnId: 'status',
            title: 'Trạng thái',
            options: [
              { label: 'Hoạt động', value: 'yes' },
              { label: 'Ngừng hoạt động', value: 'no' },
            ],
          },
          {
            columnId: 'default',
            title: 'Mặc định',
            options: [
              { label: 'Mặc định', value: 'yes' },
              { label: 'Không mặc định', value: 'no' },
            ],
          },
          {
            columnId: 'paid',
            title: 'Trả phí',
            options: [
              { label: 'Trả phí', value: 'yes' },
              { label: 'Miễn phí', value: 'no' },
            ],
          },
        ],
      }}
      pagination={paginationConfig}
      bulkActions={{ enabled: false }}
      isLoading={isLoading}
      isError={isError}
      errorMessage='Không thể tải danh sách gói.'
      emptyMessage='Không tìm thấy gói.'
    />
  )
}
