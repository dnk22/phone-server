import { type ColumnDef } from '@tanstack/react-table'
import { type MultimediaWorkflow } from '../types/workflow.types'

export const multimediaWorkflowColumns: ColumnDef<MultimediaWorkflow>[] = [
  { accessorKey: 'name', header: 'Name' },
  { accessorKey: 'type', header: 'Type' },
  { accessorKey: 'version', header: 'Version' },
  { accessorKey: 'status', header: 'Status' },
  { accessorKey: 'updated_at', header: 'Updated At' },
  {
    id: 'actions',
    header: 'Actions',
    cell: () => null,
    enableHiding: false,
    enableSorting: false,
  },
]
