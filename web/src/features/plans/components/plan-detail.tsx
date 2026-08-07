import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { type PlanDetail as PlanDetailType } from '../types/plan.types'
import { formatPlanDate, formatPlanPrice } from '../utils/plan-utils'
import { PlanStatusBadge } from './plan-status-badge'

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

export function PlanDetail({
  plan,
  productName,
}: {
  plan: PlanDetailType
  productName?: string
}) {
  return (
    <div className='space-y-4'>
      <Card className='border-none shadow-none'>
        <CardHeader>
          <CardTitle>Thông tin gói</CardTitle>
        </CardHeader>
        <CardContent>
          <div className='divide-y border'>
            <Row label='Code'>{plan.code}</Row>
            <Row label='Tên gói'>{plan.name}</Row>
            <Row label='Sản phẩm'>{productName ?? plan.product_id}</Row>
            <Row label='Mô tả'>{plan.description || '—'}</Row>
            <Row label='Gói mặc định'>
              <PlanStatusBadge
                value={plan.is_default}
                trueLabel='Mặc định'
                falseLabel='Không mặc định'
              />
            </Row>
            <Row label='Trả phí'>
              <PlanStatusBadge
                value={plan.is_paid}
                trueLabel='Có trả phí'
                falseLabel='Miễn phí'
              />
            </Row>
            <Row label='Thời hạn'>
              {plan.duration_value && plan.duration_unit
                ? `${plan.duration_value} ${plan.duration_unit}`
                : 'Không giới hạn'}
            </Row>
            <Row label='Giá'>
              {formatPlanPrice(plan.price_amount, plan.currency)}
            </Row>
            <Row label='Trạng thái'>
              <PlanStatusBadge
                value={plan.is_active}
                trueLabel='Hoạt động'
                falseLabel='Ngừng hoạt động'
              />
            </Row>
            <Row label='Thứ tự'>{plan.sort_order}</Row>
            <Row label='Ngày tạo'>{formatPlanDate(plan.created_at)}</Row>
            <Row label='Ngày cập nhật'>{formatPlanDate(plan.updated_at)}</Row>
          </div>
        </CardContent>
      </Card>
      <Card className='border-none shadow-none'>
        <CardHeader>
          <CardTitle>Quyền của gói</CardTitle>
        </CardHeader>
        <CardContent>
          <div className='divide-y border'>
            {plan.permissions.map((permission) => (
              <div
                key={permission.id}
                className='grid grid-cols-[1fr_auto] items-center gap-4 p-4'
              >
                <div>
                  <p className='text-sm font-medium'>{permission.name}</p>
                  <p className='text-xs text-muted-foreground'>
                    {permission.code}
                    {permission.description
                      ? ` · ${permission.description}`
                      : ''}
                  </p>
                </div>
                <PlanStatusBadge
                  value={permission.is_active}
                  trueLabel='Hoạt động'
                  falseLabel='Ngừng'
                />
              </div>
            ))}
            {!plan.permissions.length ? (
              <p className='p-6 text-center text-sm text-muted-foreground'>
                Chưa gán quyền cho gói này.
              </p>
            ) : null}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
