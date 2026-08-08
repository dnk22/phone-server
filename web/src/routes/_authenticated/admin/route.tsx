import { Outlet, createFileRoute } from '@tanstack/react-router'
import { requireSystemAdmin } from '@/app/navigation'

export const Route = createFileRoute('/_authenticated/admin')({
  beforeLoad: ({ context, location }) =>
    requireSystemAdmin(context, location.href),
  component: Outlet,
})
