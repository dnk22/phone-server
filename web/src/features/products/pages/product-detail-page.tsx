import { getRouteApi, useNavigate } from '@tanstack/react-router'
import { getApiErrorMessage } from '@/services/api/api-error'
import { ArrowLeft, Pencil } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Main } from '@/components/layout/Main'
import { ProductDetail } from '../components/product-detail'
import { ProductDetailSkeleton } from '../components/product-detail-skeleton'
import { ProductPageHeader } from '../components/product-page-header'
import { useProduct } from '../hooks/use-product'

const route = getRouteApi('/_authenticated/cms/_system/products/$productId')

export function ProductDetailPage() {
  const { productId } = route.useParams()
  const navigate = useNavigate()
  const productQuery = useProduct(productId)
  const product = productQuery.data

  return (
    <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
      <ProductPageHeader
        title={product?.name ?? 'Chi tiết sản phẩm'}
        description='Xem thông tin sản phẩm.'
        actions={
          <div className='flex gap-2'>
            <Button
              variant='outline'
              onClick={() => navigate({ to: '/cms/products', search: {} })}
            >
              <ArrowLeft size={18} />
              Quay lại
            </Button>
            <Button
              disabled={!product}
              onClick={() =>
                navigate({
                  to: '/cms/products/$productId/edit',
                  params: { productId },
                })
              }
            >
              <Pencil size={18} />
              Sửa sản phẩm
            </Button>
          </div>
        }
      />

      {productQuery.isLoading ? <ProductDetailSkeleton /> : null}
      {!productQuery.isLoading && product ? (
        <ProductDetail product={product} />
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
