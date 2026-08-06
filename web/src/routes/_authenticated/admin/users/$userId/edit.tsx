import { createFileRoute } from '@tanstack/react-router'
import { UserEditPage } from '@/features/users/user-edit-page'

export const Route = createFileRoute('/_authenticated/admin/users/$userId/edit')({
  component: UserEditPage,
})
