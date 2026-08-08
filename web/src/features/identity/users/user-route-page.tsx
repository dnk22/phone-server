import { Outlet, useRouterState } from '@tanstack/react-router'
import { UserDetailPage } from './user-detail-page'

export function UserRoutePage() {
  const pathname = useRouterState({
    select: (state) => state.location.pathname,
  })

  if (pathname.endsWith('/edit')) {
    return <Outlet />
  }

  return <UserDetailPage />
}
