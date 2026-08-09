import { DataTable } from '@/components/data-table'
import { type AutomationWorkflow } from '../types/workflow.types'
import { automationWorkflowColumns } from './workflow-columns'

type AutomationWorkflowTableProps = {
  data: AutomationWorkflow[]
  isLoading: boolean
  isError: boolean
}

export function AutomationWorkflowTable({
  data,
  isLoading,
  isError,
}: AutomationWorkflowTableProps) {
  return (
    <DataTable
      data={data}
      columns={automationWorkflowColumns}
      toolbar={{ enabled: false }}
      pagination={{ enabled: false }}
      bulkActions={{ enabled: false }}
      isLoading={isLoading}
      isError={isError}
      emptyMessage='No workflows yet'
      errorMessage='Unable to load automation workflows.'
    />
  )
}
