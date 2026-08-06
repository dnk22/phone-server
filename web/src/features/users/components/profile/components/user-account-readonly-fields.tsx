import { type UserDetail } from '../../../api/users.types'
import {
  formatDateTime,
  formatEmptyValue,
} from '../../../utils/user-formatters'
import { DetailRow } from './detail-row'
import { UserStatusBadge } from './user-status-badge'

type UserAccountReadonlyFieldsProps = {
  user: UserDetail
}

export function UserAccountReadonlyFields({
  user,
}: UserAccountReadonlyFieldsProps) {
  return (
    <div className='grid gap-0 divide-y overflow-hidden border'>
      <DetailRow label='Email' value={formatEmptyValue(user.email)} />
      <DetailRow label='Username' value={formatEmptyValue(user.username)} />
      <DetailRow label='Họ tên' value={formatEmptyValue(user.full_name)} />
      <div className='grid grid-cols-3 gap-4 p-4'>
        <div className='text-sm font-medium'>Trạng thái</div>
        <div className='col-span-2'>
          <UserStatusBadge user={user} />
        </div>
      </div>
      <DetailRow label='Ngày tạo' value={formatDateTime(user.created_at)} />
      <DetailRow
        label='Ngày cập nhật'
        value={formatDateTime(user.updated_at)}
      />
      <DetailRow
        label='Lần đăng nhập gần nhất'
        value={formatDateTime(user.last_login_at)}
      />
    </div>
  )
}
