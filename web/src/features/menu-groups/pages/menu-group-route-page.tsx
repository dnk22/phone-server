import { Outlet, useRouterState } from '@tanstack/react-router'
import { MenuGroupDetailPage } from './menu-group-detail-page'

export function MenuGroupRoutePage() {
  const pathname = useRouterState({
    select: (state) => state.location.pathname,
  })
  return pathname.endsWith('/edit') ? <Outlet /> : <MenuGroupDetailPage />
}
