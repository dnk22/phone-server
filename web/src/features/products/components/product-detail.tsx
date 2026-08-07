import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { type ProductDetail as ProductDetailType } from '../types/product.types'
import { formatProductDate, formatProductValue } from '../utils/product-utils'
import { ProductBooleanBadge } from './product-boolean-badge'

type ProductDetailProps = {
  product: ProductDetailType
}

function DetailRow({
  label,
  children,
}: {
  label: string
  children: React.ReactNode
}) {
  return (
    <div className='grid grid-cols-3 gap-4 p-4'>
      <div className='text-sm font-medium'>{label}</div>
      <div className='col-span-2 text-sm text-muted-foreground'>{children}</div>
    </div>
  )
}

export function ProductDetail({ product }: ProductDetailProps) {
  return (
    <Card className='border-none shadow-none'>
      <CardHeader>
        <CardTitle>Thông tin sản phẩm</CardTitle>
      </CardHeader>
      <CardContent>
        <div className='grid gap-0 divide-y overflow-hidden border'>
          <DetailRow label='ID'>{product.id}</DetailRow>
          <DetailRow label='Code'>{product.code}</DetailRow>
          <DetailRow label='Tên sản phẩm'>{product.name}</DetailRow>
          <DetailRow label='Mô tả'>
            {formatProductValue(product.description)}
          </DetailRow>
          <DetailRow label='Trạng thái'>
            <ProductBooleanBadge
              value={product.is_active}
              enabledLabel='Đang hoạt động'
              disabledLabel='Ngừng hoạt động'
            />
          </DetailRow>
          <DetailRow label='Cho phép đăng ký'>
            <ProductBooleanBadge
              value={product.is_registration_enabled}
              enabledLabel='Cho phép'
              disabledLabel='Không cho phép'
            />
          </DetailRow>
          <DetailRow label='Thứ tự'>{product.sort_order}</DetailRow>
          <DetailRow label='Ngày tạo'>
            {formatProductDate(product.created_at)}
          </DetailRow>
          <DetailRow label='Ngày cập nhật'>
            {formatProductDate(product.updated_at)}
          </DetailRow>
        </div>
      </CardContent>
    </Card>
  )
}
