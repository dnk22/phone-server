import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { type Feature, type FeaturePermission } from '../types/feature.types'
import { formatFeatureDate } from '../utils/feature-utils'
import { FeaturePermissionTable } from './feature-permission-table'
import { FeatureStatusBadge } from './feature-status-badge'

function Row({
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

export function FeatureDetail({
  feature,
  permissions,
  isPermissionsLoading,
}: {
  feature: Feature
  permissions: FeaturePermission[]
  isPermissionsLoading?: boolean
}) {
  return (
    <div className='space-y-4'>
      <Card className='border-none shadow-none'>
        <CardHeader>
          <CardTitle>Thông tin tính năng</CardTitle>
        </CardHeader>
        <CardContent>
          <div className='divide-y border'>
            <Row label='Code'>{feature.code}</Row>
            <Row label='Sản phẩm'>
              {feature.product_name} ({feature.product_code})
            </Row>
            <Row label='Tên tính năng'>{feature.name}</Row>
            <Row label='Mô tả'>{feature.description || '—'}</Row>
            <Row label='Trạng thái'>
              <FeatureStatusBadge active={feature.is_active} />
            </Row>
            <Row label='Ngày tạo'>{formatFeatureDate(feature.created_at)}</Row>
            <Row label='Ngày cập nhật'>
              {formatFeatureDate(feature.updated_at)}
            </Row>
          </div>
        </CardContent>
      </Card>
      <Card className='border-none shadow-none'>
        <CardHeader>
          <CardTitle>Quyền thuộc tính năng</CardTitle>
        </CardHeader>
        <CardContent>
          <FeaturePermissionTable
            permissions={permissions}
            isLoading={isPermissionsLoading}
          />
        </CardContent>
      </Card>
    </div>
  )
}
