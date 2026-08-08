import { createFileRoute } from '@tanstack/react-router'
import { UserEditPage } from '@/features/identity/users/user-edit-page'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/users/$userId/edit'
)({
  component: UserEditPage,
})
