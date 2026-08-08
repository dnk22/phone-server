import { Outlet, useRouterState } from '@tanstack/react-router'
import { ProductDetailPage } from './product-detail-page'

export function ProductRoutePage() {
  const pathname = useRouterState({
    select: (state) => state.location.pathname,
  })

  if (pathname.endsWith('/edit')) {
    return <Outlet />
  }

  return <ProductDetailPage />
}
