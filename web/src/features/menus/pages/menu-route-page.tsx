import { Outlet, useRouterState } from '@tanstack/react-router'
import { MenuDetailPage } from './menu-detail-page'

export function MenuRoutePage() {
  const pathname = useRouterState({
    select: (state) => state.location.pathname,
  })
  return pathname.endsWith('/edit') ? <Outlet /> : <MenuDetailPage />
}
