import { env } from '@/config/env'
import { ExternalLink } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Main } from '@/components/layout/Main'
import { AutomationWorkflowTable } from '../components/workflow-table'
import { useAutomationWorkflows } from '../hooks/use-automation-workflows'

export function AutomationWorkflowListPage() {
  const workflowsQuery = useAutomationWorkflows()
  const editorUrl = env.n8nEditorUrl

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <div className='flex flex-wrap items-end justify-between gap-2'>
        <div>
          <h2 className='text-2xl font-bold tracking-tight'>
            Automation Workflows
          </h2>
        </div>
        <Button
          type='button'
          disabled={!editorUrl}
          title={
            editorUrl ? undefined : 'VITE_N8N_EDITOR_URL is not configured'
          }
          onClick={() =>
            editorUrl && window.open(editorUrl, '_blank', 'noopener,noreferrer')
          }
        >
          <ExternalLink />
          Open n8n
        </Button>
      </div>
      <AutomationWorkflowTable
        data={workflowsQuery.data?.items ?? []}
        isLoading={workflowsQuery.isLoading}
        isError={workflowsQuery.isError}
      />
    </Main>
  )
}
