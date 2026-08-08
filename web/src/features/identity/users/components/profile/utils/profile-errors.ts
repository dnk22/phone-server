import { normalizeApiError } from '@/services/api/api-error'
import { type UserFormValues } from '../../../schemas/user-form.schema'

export function mapUserProfileApiField(
  field: string | null | undefined
): keyof UserFormValues | 'root' {
  if (
    field === 'email' ||
    field === 'password' ||
    field === 'username' ||
    field === 'full_name' ||
    field === 'is_active'
  ) {
    return field
  }

  return 'root'
}

export function getUserProfileLoadErrorMessage(error: unknown) {
  const apiError = normalizeApiError(error)

  if (apiError.status === 404) return 'User not found.'
  if (apiError.status === 403) return 'Access denied.'
  if (apiError.code === 'SUPER_ADMIN_ACCOUNT_PROTECTED') {
    return 'This system account is protected.'
  }

  return 'Unable to load user.'
}
