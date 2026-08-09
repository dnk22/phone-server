import { type ColumnDef } from '@tanstack/react-table'
import { type AutomationWorkflow } from '../types/workflow.types'

export const automationWorkflowColumns: ColumnDef<AutomationWorkflow>[] = [
  { accessorKey: 'name', header: 'Name' },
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
