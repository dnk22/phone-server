import { DataTable } from '@/components/data-table'
import { type MultimediaWorkflow } from '../types/workflow.types'
import { multimediaWorkflowColumns } from './workflow-columns'

type MultimediaWorkflowTableProps = {
  data: MultimediaWorkflow[]
  isLoading: boolean
  isError: boolean
}

export function MultimediaWorkflowTable({
  data,
  isLoading,
  isError,
}: MultimediaWorkflowTableProps) {
  return (
    <DataTable
      data={data}
      columns={multimediaWorkflowColumns}
      toolbar={{ enabled: false }}
      pagination={{ enabled: false }}
      bulkActions={{ enabled: false }}
      isLoading={isLoading}
      isError={isError}
      emptyMessage='No workflows yet'
      errorMessage='Unable to load multimedia workflows.'
    />
  )
}
