import { cn } from '@/lib/utils'
import { useDataTable } from './hooks/use-data-table'
import { type DataTableProps } from './model/types'
import { DataTableBulkActions } from './ui/bulk-actions'
import { DataTablePagination } from './ui/pagination'
import { DataTableContent } from './ui/table-content'
import { DataTableToolbar } from './ui/toolbar'

export function DataTable<TData, TValue>({
  data,
  columns,
  state,
  onStateChange,
  toolbar,
  pagination,
  bulkActions,
  tableOptions,
  renderBulkActions,
  emptyMessage = 'No results.',
  errorMessage = 'Unable to load data.',
  loadingSkeletonRows = 10,
  isLoading = false,
  isError = false,
  className,
  tableClassName,
  headerRowClassName,
  bodyRowClassName,
  headerCellClassName,
  bodyCellClassName,
}: DataTableProps<TData, TValue>) {
  const table = useDataTable({
    data,
    columns,
    state,
    onStateChange,
    pagination,
    tableOptions,
  })

  return (
    <div
      className={cn(
        'max-sm:has-[div[role="toolbar"]]:mb-16',
        'flex flex-1 flex-col gap-4',
        className
      )}
    >
      {toolbar?.enabled !== false ? (
        <DataTableToolbar
          table={table}
          searchPlaceholder={toolbar?.searchPlaceholder}
          searchKey={toolbar?.searchKey}
          showViewOptions={toolbar?.showViewOptions}
          filters={toolbar?.filters}
        />
      ) : null}
      <DataTableContent
        table={table}
        columns={columns}
        emptyMessage={emptyMessage}
        errorMessage={errorMessage}
        isLoading={isLoading}
        isError={isError}
        loadingSkeletonRows={loadingSkeletonRows}
        tableClassName={tableClassName}
        headerRowClassName={headerRowClassName}
        bodyRowClassName={bodyRowClassName}
        headerCellClassName={headerCellClassName}
        bodyCellClassName={bodyCellClassName}
      />
      {pagination?.enabled !== false ? (
        <DataTablePagination table={table} className={pagination?.className} />
      ) : null}
      {bulkActions?.enabled !== false ? (
        <DataTableBulkActions
          table={table}
          entityName={bulkActions?.entityName ?? 'row'}
        >
          {renderBulkActions?.(table)}
        </DataTableBulkActions>
      ) : null}
    </div>
  )
}
