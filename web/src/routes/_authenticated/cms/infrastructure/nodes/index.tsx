import { createFileRoute } from '@tanstack/react-router'
import { requireFeature } from '@/app/navigation'
import { Infrastructure } from '@/features/infrastructure'

export const Route = createFileRoute(
  '/_authenticated/cms/infrastructure/nodes/'
)({
  beforeLoad: ({ context, location }) =>
    requireFeature(context, 'infra.nodes', location.href),
  staticData: { menuCode: 'infra.nodes' },
  component: () => <Infrastructure page='nodes' />,
})
