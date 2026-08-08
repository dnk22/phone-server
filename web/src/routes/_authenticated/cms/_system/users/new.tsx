import { createFileRoute } from '@tanstack/react-router'
import { UserCreatePage } from '@/features/users/user-create-page'

export const Route = createFileRoute('/_authenticated/cms/_system/users/new')({
  component: UserCreatePage,
})
