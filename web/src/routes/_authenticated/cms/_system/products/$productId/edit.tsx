import { createFileRoute } from '@tanstack/react-router'
import { ProductEditPage } from '@/features/catalog/products/pages/product-edit-page'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/products/$productId/edit'
)({
  component: ProductEditPage,
})
