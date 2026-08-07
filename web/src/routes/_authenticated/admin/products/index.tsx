import { createFileRoute } from '@tanstack/react-router'
import { ProductListPage } from '@/features/products'
import { productFiltersSchema } from '@/features/products/schemas/product-filters-schema'

export const Route = createFileRoute('/_authenticated/admin/products/')({
  validateSearch: productFiltersSchema,
  component: ProductListPage,
})
