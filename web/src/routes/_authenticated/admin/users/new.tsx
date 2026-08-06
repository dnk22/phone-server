import { createFileRoute } from '@tanstack/react-router'
import { UserCreatePage } from '@/features/users/user-create-page'

export const Route = createFileRoute('/_authenticated/admin/users/new')({
  component: UserCreatePage,
})
