import { type UserDetail } from '../../../api/users.types'
import { formatDateTime } from '../../../utils/user-formatters'
import { DetailRow } from './detail-row'

type UserAccountEditMetaProps = {
  user: UserDetail
}

export function UserAccountEditMeta({ user }: UserAccountEditMetaProps) {
  return (
    <div className='grid gap-0 divide-y overflow-hidden border'>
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
