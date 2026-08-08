import { createFileRoute } from '@tanstack/react-router'
import {
  navigationMenusQueryOptions,
  requireAuthenticated,
} from '@/app/navigation'
import { AuthenticatedLayout } from '@/components/layout/AuthenticatedLayout'

export const Route = createFileRoute('/_authenticated/cms')({
  beforeLoad: async ({ context, location }) => {
    await requireAuthenticated(context, location.href)
    await context.queryClient.ensureQueryData(navigationMenusQueryOptions())
  },
  component: AuthenticatedLayout,
})
