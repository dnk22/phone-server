import { createFileRoute } from '@tanstack/react-router'
import { ProductRoutePage } from '@/features/catalog/products/pages/product-route-page'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/products/$productId'
)({
  component: ProductRoutePage,
})
