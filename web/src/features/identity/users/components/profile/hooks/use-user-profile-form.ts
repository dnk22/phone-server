import { useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { normalizeApiError } from '@/services/api/api-error'
import { type UserDetail } from '../../../api/users.types'
import {
  createUserFormSchema,
  updateUserFormSchema,
  type UserFormValues,
} from '../../../schemas/user-form.schema'
import { userDetailToFormValues } from '../../../utils/user-form-mappers'
import { type UserProfileMode } from '../types/user-profile.types'
import { mapUserProfileApiField } from '../utils/profile-errors'

const defaultValues: UserFormValues = {
  email: '',
  username: '',
  full_name: '',
  password: '',
  confirm_password: '',
  is_active: true,
}

type UseUserProfileFormArgs = {
  mode: UserProfileMode
  user?: UserDetail
  onSubmit?: (values: UserFormValues) => Promise<void> | void
}

export function useUserProfileForm({
  mode,
  user,
  onSubmit,
}: UseUserProfileFormArgs) {
  const isCreate = mode === 'create'
  const form = useForm<UserFormValues>({
    resolver: (values, context, options) => {
      const schema = isCreate ? createUserFormSchema : updateUserFormSchema
      return zodResolver(schema)(values, context, {
        ...options,
        names: undefined,
      })
    },
    defaultValues: user ? userDetailToFormValues(user) : defaultValues,
  })

  useEffect(() => {
    if (user) {
      form.reset(userDetailToFormValues(user))
    }
  }, [form, user])

  async function submit(values: UserFormValues) {
    if (!onSubmit) return
    form.clearErrors()

    try {
      await onSubmit(values)
    } catch (error) {
      const apiError = normalizeApiError(error)
      form.setError(mapUserProfileApiField(apiError.field), {
        message: apiError.message,
      })
    }
  }

  return {
    form,
    submit,
    isPasswordTouched: Boolean(form.formState.dirtyFields.password),
  }
}
