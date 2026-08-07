import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { type Permission } from '../types/permission.types'
import {
  formatPermissionDate,
  formatPermissionValue,
} from '../utils/permission-utils'
import { PermissionStatusBadge } from './permission-status-badge'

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
      <div className='col-span-2 min-w-0 text-sm break-words text-muted-foreground'>
        {children}
      </div>
    </div>
  )
}

export function PermissionDetail({ permission }: { permission: Permission }) {
  return (
    <Card className='border-none shadow-none'>
      <CardHeader>
        <CardTitle>Thông tin quyền</CardTitle>
      </CardHeader>
      <CardContent>
        <div className='grid gap-0 divide-y overflow-hidden border'>
          <DetailRow label='ID'>{permission.id}</DetailRow>
          <DetailRow label='Code'>{permission.code}</DetailRow>
          <DetailRow label='Tên quyền'>{permission.name}</DetailRow>
          <DetailRow label='Mô tả'>
            {formatPermissionValue(permission.description)}
          </DetailRow>
          <DetailRow label='Tên sản phẩm'>{permission.product.name}</DetailRow>
          <DetailRow label='Code sản phẩm'>{permission.product.code}</DetailRow>
          <DetailRow label='Trạng thái'>
            <PermissionStatusBadge active={permission.is_active} />
          </DetailRow>
          <DetailRow label='Ngày tạo'>
            {formatPermissionDate(permission.created_at)}
          </DetailRow>
          <DetailRow label='Ngày cập nhật'>
            {formatPermissionDate(permission.updated_at)}
          </DetailRow>
        </div>
      </CardContent>
    </Card>
  )
}
