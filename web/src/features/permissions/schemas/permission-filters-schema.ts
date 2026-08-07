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

export const permissionFiltersSchema = z.object({
  page: z.coerce.number().int().min(1).optional().catch(1),
  page_size: z.coerce.number().int().min(1).max(100).optional().catch(20),
  search: z.string().optional().catch(''),
  product_id: z.string().optional().catch(undefined),
  is_active: booleanSearchSchema,
})

export type PermissionFilters = z.infer<typeof permissionFiltersSchema>
