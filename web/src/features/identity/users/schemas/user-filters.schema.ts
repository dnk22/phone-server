import { z } from 'zod'

const booleanSearchSchema = z
  .union([z.boolean(), z.enum(['true', 'false'])])
  .optional()
  .catch(undefined)
  .transform((value) => {
    if (value === 'true') return true
    if (value === 'false') return false
    return value
  })

export const usersSearchSchema = z.object({
  page: z.coerce.number().int().min(1).optional().catch(1),
  page_size: z.coerce.number().int().min(1).max(100).optional().catch(20),
  search: z.string().optional().catch(''),
  is_active: booleanSearchSchema,
  role_code: z.string().optional().catch(undefined),
  sort_by: z
    .enum(['created_at', 'email', 'full_name', 'last_login_at', 'username'])
    .optional()
    .catch(undefined),
  sort_order: z.enum(['asc', 'desc']).optional().catch('desc'),
})

export type UsersSearch = z.infer<typeof usersSearchSchema>
