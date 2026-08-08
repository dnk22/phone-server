import { createFileRoute } from '@tanstack/react-router'
import { UserRoutePage } from '@/features/identity/users/user-route-page'

export const Route = createFileRoute(
  '/_authenticated/cms/_system/users/$userId'
)({
  component: UserRoutePage,
})
