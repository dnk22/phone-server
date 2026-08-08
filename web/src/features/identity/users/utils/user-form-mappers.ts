import {
  type CreateUserRequest,
  type UpdateUserRequest,
  type UserDetail,
} from '../api/users.types'
import {
  type CreateUserFormValues,
  type UpdateUserFormValues,
  type UserFormValues,
} from '../schemas/user-form.schema'

function emptyToNull(value: string) {
  const trimmed = value.trim()
  return trimmed || null
}

export function userDetailToUpdateFormValues(
  user: UserDetail
): UpdateUserFormValues {
  return {
    email: user.email,
    username: user.username ?? '',
    full_name: user.full_name ?? '',
    is_active: user.is_active,
  }
}

export function userDetailToFormValues(user: UserDetail): UserFormValues {
  return {
    ...userDetailToUpdateFormValues(user),
    password: '',
    confirm_password: '',
    is_active: user.is_active,
  }
}

export function createFormValuesToRequest(
  values: CreateUserFormValues
): CreateUserRequest {
  return {
    email: values.email.trim(),
    password: values.password.trim(),
    username: emptyToNull(values.username),
    full_name: emptyToNull(values.full_name),
    is_active: true,
  }
}

export function updateFormValuesToRequest(
  values: UpdateUserFormValues
): UpdateUserRequest {
  return {
    username: emptyToNull(values.username),
    full_name: emptyToNull(values.full_name),
  }
}
