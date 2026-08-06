import { type ReactNode } from 'react'
import {
  type ColumnDef,
  type ColumnFiltersState,
  type OnChangeFn,
  type PaginationState,
  type RowSelectionState,
  type SortingState,
  type Table as ReactTable,
  type TableOptions,
  type VisibilityState,
} from '@tanstack/react-table'

export type DataTableToolbarFilter = {
  columnId: string
  title: string
  options: {
    label: string
    value: string
    icon?: React.ComponentType<{ className?: string }>
  }[]
}

export type DataTableToolbarConfig = {
  enabled?: boolean
  searchPlaceholder?: string
  searchKey?: string
  showViewOptions?: boolean
  filters?: DataTableToolbarFilter[]
}

export type DataTablePaginationConfig = {
  enabled?: boolean
  className?: string
  pageCount?: number
  manual?: boolean
}

export type DataTableBulkActionsConfig = {
  enabled?: boolean
  entityName?: string
}

export type DataTableControlledState = {
  sorting?: SortingState
  columnFilters?: ColumnFiltersState
  pagination?: PaginationState
  rowSelection?: RowSelectionState
  columnVisibility?: VisibilityState
  globalFilter?: string
}

export type DataTableStateHandlers = {
  onSortingChange?: OnChangeFn<SortingState>
  onColumnFiltersChange?: OnChangeFn<ColumnFiltersState>
  onPaginationChange?: OnChangeFn<PaginationState>
  onRowSelectionChange?: OnChangeFn<RowSelectionState>
  onColumnVisibilityChange?: OnChangeFn<VisibilityState>
  onGlobalFilterChange?: OnChangeFn<string>
}

export type DataTableOptions<TData> = Partial<
  Omit<
    TableOptions<TData>,
    | 'columns'
    | 'data'
    | 'getCoreRowModel'
    | 'state'
    | keyof DataTableStateHandlers
  >
>

export type DataTableProps<TData, TValue> = {
  data: TData[]
  columns: ColumnDef<TData, TValue>[]
  state?: DataTableControlledState
  onStateChange?: DataTableStateHandlers
  toolbar?: DataTableToolbarConfig
  pagination?: DataTablePaginationConfig
  bulkActions?: DataTableBulkActionsConfig
  tableOptions?: DataTableOptions<TData>
  renderBulkActions?: (table: ReactTable<TData>) => ReactNode
  emptyMessage?: string
  loadingMessage?: string
  errorMessage?: string
  loadingSkeletonRows?: number
  isLoading?: boolean
  isError?: boolean
  className?: string
  tableClassName?: string
  headerRowClassName?: string
  bodyRowClassName?: string
  headerCellClassName?: string
  bodyCellClassName?: string
}
