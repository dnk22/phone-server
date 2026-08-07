import { createFileRoute } from '@tanstack/react-router'
import { ProductRoutePage } from '@/features/products/pages/product-route-page'

export const Route = createFileRoute(
  '/_authenticated/admin/products/$productId'
)({
  component: ProductRoutePage,
})
