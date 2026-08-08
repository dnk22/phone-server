import { getRouteApi } from '@tanstack/react-router'
import { Main } from '@/components/layout/Main'
import { ProductPageHeader } from '../components/product-page-header'
import { ProductTable } from '../components/product-table'
import { useProducts } from '../hooks/use-products'
import { toListProductsParams } from '../utils/product-utils'

const route = getRouteApi('/_authenticated/cms/_system/products/')

export function ProductListPage() {
  const search = route.useSearch()
  const navigate = route.useNavigate()
  const productsQuery = useProducts(toListProductsParams(search))

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <ProductPageHeader
        title='Danh sách sản phẩm'
        description='Quản lý thông tin và trạng thái sản phẩm.'
      />
      <ProductTable
        data={productsQuery.data?.items ?? []}
        meta={productsQuery.data?.meta}
        search={search}
        navigate={navigate}
        isLoading={productsQuery.isLoading}
        isError={productsQuery.isError}
      />
    </Main>
  )
}
