import { Outlet, useRouterState } from '@tanstack/react-router'
import { PlanDetailPage } from './plan-detail-page'

export function PlanRoutePage() {
  const pathname = useRouterState({
    select: (state) => state.location.pathname,
  })
  return pathname.endsWith('/edit') ? <Outlet /> : <PlanDetailPage />
}
