import { createFileRoute } from '@tanstack/react-router'
import { requireFeature } from '@/app/navigation'
import { MultimediaWorkflowListPage } from '@/features/multimedia/workflows'

export const Route = createFileRoute(
  '/_authenticated/cms/multimedia/workflows/'
)({
  beforeLoad: ({ context, location }) =>
    requireFeature(context, 'media.workflow', location.href),
  staticData: { menuCode: 'media.workflow' },
  component: MultimediaWorkflowListPage,
})
