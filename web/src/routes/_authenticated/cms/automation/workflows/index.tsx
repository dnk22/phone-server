import { createFileRoute } from '@tanstack/react-router'
import { requireFeature } from '@/app/navigation'
import { AutomationWorkflowListPage } from '@/features/automation/workflows'

export const Route = createFileRoute(
  '/_authenticated/cms/automation/workflows/'
)({
  beforeLoad: ({ context, location }) =>
    requireFeature(context, 'auto.workflow', location.href),
  staticData: { menuCode: 'auto.workflow' },
  component: AutomationWorkflowListPage,
})
