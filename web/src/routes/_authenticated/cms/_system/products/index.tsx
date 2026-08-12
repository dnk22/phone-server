import { createFileRoute } from '@tanstack/react-router'
import { ProductListPage } from '@/features/catalog/products'
import { productFiltersSchema } from '@/features/catalog/products/schemas/product-filters-schema'

export const Route = createFileRoute('/_authenticated/cms/_system/products/')({
  validateSearch: productFiltersSchema,
  staticData: { menuCode: 'admin.products' },
  component: ProductListPage,
})
