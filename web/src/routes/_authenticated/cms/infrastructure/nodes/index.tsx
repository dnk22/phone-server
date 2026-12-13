import { createFileRoute } from '@tanstack/react-router'
import { requireFeature } from '@/app/navigation'
import { Infrastructure } from '@/features/infrastructure'
import { parseNodeSearch } from '@/features/infrastructure/presentation'

export const Route = createFileRoute(
  '/_authenticated/cms/infrastructure/nodes/'
)({
  validateSearch: parseNodeSearch,
  beforeLoad: ({ context, location }) =>
    requireFeature(context, 'infra.nodes', location.href),
  staticData: { menuCode: 'infra.nodes' },
  component: NodesPage,
})

function NodesPage() {
  const selection = Route.useSearch()
  const navigate = Route.useNavigate()

  return (
    <Infrastructure
      page='nodes'
      selection={selection}
      onSelectionChange={(search) => void navigate({ search, replace: true })}
    />
  )
}
