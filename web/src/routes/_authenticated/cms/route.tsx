import { createFileRoute } from '@tanstack/react-router'
import { requireAuthenticated } from '@/app/navigation'
import { AuthenticatedLayout } from '@/components/layout/AuthenticatedLayout'

export const Route = createFileRoute('/_authenticated/cms')({
  beforeLoad: async ({ context, location }) => {
    await requireAuthenticated(context, location.href)
  },
  component: AuthenticatedLayout,
})
