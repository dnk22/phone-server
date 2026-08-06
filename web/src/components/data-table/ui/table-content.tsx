import {
  type ColumnDef,
  type Table as ReactTable,
  flexRender,
} from '@tanstack/react-table'
import { cn } from '@/lib/utils'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Skeleton } from '@/components/ui/skeleton'

type DataTableContentProps<TData, TValue> = {
  table: ReactTable<TData>
  columns: ColumnDef<TData, TValue>[]
  emptyMessage: string
  errorMessage: string
  isLoading: boolean
  isError: boolean
  loadingSkeletonRows: number
  tableClassName?: string
  headerRowClassName?: string
  bodyRowClassName?: string
  headerCellClassName?: string
  bodyCellClassName?: string
}

export function DataTableContent<TData, TValue>({
  table,
  columns,
  emptyMessage,
  errorMessage,
  isLoading,
  isError,
  loadingSkeletonRows,
  tableClassName,
  headerRowClassName,
  bodyRowClassName,
  headerCellClassName,
  bodyCellClassName,
}: DataTableContentProps<TData, TValue>) {
  return (
    <div className='overflow-hidden rounded-md border'>
      <Table className={tableClassName}>
        <TableHeader>
          {table.getHeaderGroups().map((headerGroup) => (
            <TableRow
              key={headerGroup.id}
              className={cn('group/row', headerRowClassName)}
            >
              {headerGroup.headers.map((header) => (
                <TableHead
                  key={header.id}
                  colSpan={header.colSpan}
                  className={cn(
                    'bg-background group-hover/row:bg-muted group-data-[state=selected]/row:bg-muted',
                    header.column.columnDef.meta?.className,
                    header.column.columnDef.meta?.thClassName,
                    headerCellClassName
                  )}
                >
                  {header.isPlaceholder
                    ? null
                    : flexRender(
                        header.column.columnDef.header,
                        header.getContext()
                      )}
                </TableHead>
              ))}
            </TableRow>
          ))}
        </TableHeader>
        <TableBody>
          {isLoading ? (
            <LoadingRows
              table={table}
              rows={loadingSkeletonRows}
              bodyRowClassName={bodyRowClassName}
              bodyCellClassName={bodyCellClassName}
            />
          ) : table.getRowModel().rows?.length ? (
            table.getRowModel().rows.map((row) => (
              <TableRow
                key={row.id}
                data-state={row.getIsSelected() && 'selected'}
                className={cn('group/row', bodyRowClassName)}
              >
                {row.getVisibleCells().map((cell) => (
                  <TableCell
                    key={cell.id}
                    className={cn(
                      'bg-background group-hover/row:bg-muted group-data-[state=selected]/row:bg-muted',
                      cell.column.columnDef.meta?.className,
                      cell.column.columnDef.meta?.tdClassName,
                      bodyCellClassName
                    )}
                  >
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </TableCell>
                ))}
              </TableRow>
            ))
          ) : (
            <TableRow>
              <TableCell colSpan={columns.length} className='h-24 text-center'>
                {isError ? errorMessage : emptyMessage}
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>
    </div>
  )
}

function LoadingRows<TData>({
  table,
  rows,
  bodyRowClassName,
  bodyCellClassName,
}: {
  table: ReactTable<TData>
  rows: number
  bodyRowClassName?: string
  bodyCellClassName?: string
}) {
  const visibleColumns = table.getVisibleLeafColumns()
  const rowCount = Math.max(rows, 1)

  return Array.from({ length: rowCount }).map((_, rowIndex) => (
    <TableRow key={`loading-${rowIndex}`} className={cn('group/row', bodyRowClassName)}>
      {visibleColumns.map((column) => (
        <TableCell
          key={`${rowIndex}-${column.id}`}
          className={cn(
            'bg-background group-hover/row:bg-muted',
            column.columnDef.meta?.className,
            column.columnDef.meta?.tdClassName,
            bodyCellClassName
          )}
        >
          <Skeleton className='h-5 w-full' />
        </TableCell>
      ))}
    </TableRow>
  ))
}
