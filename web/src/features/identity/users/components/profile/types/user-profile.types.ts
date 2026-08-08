import { type ReactNode } from 'react'
import { type UserDetail, type UserProductSubscription } from '../../../api/users.types'
import { type UserFormValues } from '../../../schemas/user-form.schema'

export type UserProfileMode = 'create' | 'edit' | 'view'

export type UserProfilePageProps = {
  mode: UserProfileMode
  user?: UserDetail
  subscriptions?: UserProductSubscription[]
  isLoading?: boolean
  loadError?: unknown
  isProductsLoading?: boolean
  isProductsError?: boolean
  isSubmitting?: boolean
  isStatusPending?: boolean
  isSelf?: boolean
  onSubmit?: (values: UserFormValues) => Promise<void> | void
  onCancel?: () => void
  onBack?: () => void
  onEdit?: () => void
  onToggleStatus?: () => void
}

export type ProfileHeaderProps = {
  title: string
  description: string
  actions?: ReactNode
}
