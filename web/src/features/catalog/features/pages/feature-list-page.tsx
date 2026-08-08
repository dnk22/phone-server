import { getRouteApi } from '@tanstack/react-router'
import { Main } from '@/components/layout/Main'
import { useProducts } from '@/features/catalog/products/hooks/use-products'
import { FeaturePageHeader } from '../components/feature-page-header'
import { FeatureTable } from '../components/feature-table'
import { useFeatures } from '../hooks/use-features'
import { toListFeaturesParams } from '../utils/feature-utils'

const route = getRouteApi('/_authenticated/cms/_system/features/')

export function FeatureListPage() {
  const search = route.useSearch()
  const navigate = route.useNavigate()
  const featuresQuery = useFeatures(toListFeaturesParams(search))
  const productsQuery = useProducts({
    page: 1,
    page_size: 100,
    sort_by: 'name',
    sort_order: 'asc',
  })
  const productOptions = (productsQuery.data?.items ?? []).map((product) => ({
    label: `${product.name} (${product.code})`,
    value: product.code,
  }))

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <FeaturePageHeader
        title='Danh sách tính năng'
        description='Quản lý tính năng và metadata quyền theo sản phẩm.'
      />
      <FeatureTable
        data={featuresQuery.data?.items ?? []}
        meta={featuresQuery.data?.meta}
        search={search}
        navigate={navigate}
        productOptions={productOptions}
        isLoading={featuresQuery.isLoading}
        isError={featuresQuery.isError}
      />
    </Main>
  )
}
