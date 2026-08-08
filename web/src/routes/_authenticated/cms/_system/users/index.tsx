import { createFileRoute } from '@tanstack/react-router'
import { Users } from '@/features/users'
import { usersSearchSchema } from '@/features/users/schemas/user-filters.schema'

export const Route = createFileRoute('/_authenticated/cms/_system/users/')({
  validateSearch: usersSearchSchema,
  component: Users,
})
