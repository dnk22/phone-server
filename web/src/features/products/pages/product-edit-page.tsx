import { getRouteApi, useNavigate } from '@tanstack/react-router'
import { getApiErrorMessage } from '@/services/api/api-error'
import { Card, CardContent } from '@/components/ui/card'
import { Main } from '@/components/layout/Main'
import { ProductDetailSkeleton } from '../components/product-detail-skeleton'
import { ProductForm } from '../components/product-form'
import { ProductPageHeader } from '../components/product-page-header'
import { useProduct } from '../hooks/use-product'
import { useUpdateProduct } from '../hooks/use-update-product'
import { formValuesToUpdateRequest } from '../utils/product-utils'

const route = getRouteApi(
  '/_authenticated/cms/_system/products/$productId/edit'
)

export function ProductEditPage() {
  const { productId } = route.useParams()
  const navigate = useNavigate()
  const productQuery = useProduct(productId)
  const updateProduct = useUpdateProduct()
  const product = productQuery.data

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <ProductPageHeader
        title='Sửa sản phẩm'
        description='Cập nhật thông tin sản phẩm.'
      />

      {productQuery.isLoading ? <ProductDetailSkeleton /> : null}
      {!productQuery.isLoading && product ? (
        <ProductForm
          product={product}
          isSubmitting={updateProduct.isPending}
          onCancel={() =>
            navigate({
              to: '/cms/products/$productId',
              params: { productId },
            })
          }
          onSubmit={async (values) => {
            const updated = await updateProduct.mutateAsync({
              productId,
              payload: formValuesToUpdateRequest(values),
            })
            await navigate({
              to: '/cms/products/$productId',
              params: { productId: updated.id },
            })
          }}
        />
      ) : null}
      {!productQuery.isLoading && !product ? (
        <Card className='rounded-none'>
          <CardContent className='text-sm text-muted-foreground'>
            {productQuery.error
              ? getApiErrorMessage(productQuery.error)
              : 'Không tìm thấy sản phẩm.'}
          </CardContent>
        </Card>
      ) : null}
    </Main>
  )
}
