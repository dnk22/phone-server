import { Outlet, useRouterState } from '@tanstack/react-router'
import { FeatureDetailPage } from './feature-detail-page'

export function FeatureRoutePage() {
  const pathname = useRouterState({
    select: (state) => state.location.pathname,
  })
  return pathname.endsWith('/edit') ? <Outlet /> : <FeatureDetailPage />
}
