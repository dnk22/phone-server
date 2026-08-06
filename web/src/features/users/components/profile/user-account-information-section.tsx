import { type Control } from 'react-hook-form'
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { type UserDetail } from '../../api/users.types'
import { type UserFormValues } from '../../schemas/user-form.schema'
import { UserAccountEditMeta } from './components/user-account-edit-meta'
import { UserAccountFormFields } from './components/user-account-form-fields'
import { UserAccountReadonlyFields } from './components/user-account-readonly-fields'
import { UserStatusSwitchField } from './components/user-status-switch-field'
import { type UserProfileMode } from './types/user-profile.types'

type UserAccountInformationSectionProps = {
  mode: UserProfileMode
  control?: Control<UserFormValues>
  user?: UserDetail
  isPasswordTouched?: boolean
}

export function UserAccountInformationSection({
  mode,
  control,
  user,
  isPasswordTouched = false,
}: UserAccountInformationSectionProps) {
  return (
    <Card className='border-none shadow-none'>
      <CardHeader>
        <CardTitle>Thông tin tài khoản</CardTitle>
      </CardHeader>
      <CardContent>
        {mode === 'view' && user ? (
          <UserAccountReadonlyFields user={user} />
        ) : control && mode !== 'view' ? (
          <div className='space-y-4'>
            <UserAccountFormFields
              control={control}
              mode={mode}
              isPasswordTouched={isPasswordTouched}
            />
            {mode === 'edit' ? <UserStatusSwitchField control={control} /> : null}
            {mode === 'edit' && user ? <UserAccountEditMeta user={user} /> : null}
          </div>
        ) : null}
      </CardContent>
    </Card>
  )
}
