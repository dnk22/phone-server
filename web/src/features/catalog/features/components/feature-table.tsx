import { useMemo, useState } from 'react'
import { DataTable } from '@/components/data-table'
import { useFeaturesTable } from '../hooks/use-features-table'
import { type FeatureFilters } from '../schemas/feature-filters-schema'
import { type FeatureListItem, type PageMeta } from '../types/feature.types'
import { getFeatureColumns } from './feature-columns'
import { FeaturePermissionsDialog } from './feature-permissions-dialog'

type Props = {
  data: FeatureListItem[]
  meta?: PageMeta
  search: FeatureFilters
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

export function FeatureTable({
  data,
  meta,
  search,
  productOptions,
  navigate,
  isLoading,
  isError,
}: Props) {
  const [dialogFeature, setDialogFeature] = useState<FeatureListItem | null>(
    null
  )
  const columns = useMemo(() => getFeatureColumns(setDialogFeature), [])
  const { state, onStateChange, paginationConfig } = useFeaturesTable({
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
        tableOptions={{ manualFiltering: true, manualSorting: true }}
        toolbar={{
          searchPlaceholder: 'Tìm tính năng...',
          searchKey: 'name',
          filters: [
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
          ],
        }}
        pagination={paginationConfig}
        bulkActions={{ enabled: false }}
        isLoading={isLoading}
        isError={isError}
        errorMessage='Không thể tải danh sách tính năng.'
        emptyMessage='Không tìm thấy tính năng.'
      />
      <FeaturePermissionsDialog
        feature={dialogFeature}
        onOpenChange={(open) => {
          if (!open) setDialogFeature(null)
        }}
      />
    </>
  )
}
