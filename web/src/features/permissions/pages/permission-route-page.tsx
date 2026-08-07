import { Outlet, useRouterState } from '@tanstack/react-router'
import { PermissionDetailPage } from './permission-detail-page'

export function PermissionRoutePage() {
  const pathname = useRouterState({
    select: (state) => state.location.pathname,
  })

  if (pathname.endsWith('/edit')) return <Outlet />
  return <PermissionDetailPage />
}
