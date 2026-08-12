import { createFileRoute } from '@tanstack/react-router'
import { Users } from '@/features/identity/users'
import { usersSearchSchema } from '@/features/identity/users/schemas/user-filters.schema'

export const Route = createFileRoute('/_authenticated/cms/_system/users/')({
  validateSearch: usersSearchSchema,
  staticData: { menuCode: 'admin.users' },
  component: Users,
})
