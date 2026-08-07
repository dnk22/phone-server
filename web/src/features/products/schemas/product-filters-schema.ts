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

export const productFiltersSchema = z.object({
  page: z.coerce.number().int().min(1).optional().catch(1),
  page_size: z.coerce.number().int().min(1).max(100).optional().catch(20),
  search: z.string().optional().catch(''),
  is_active: booleanSearchSchema,
  is_registration_enabled: booleanSearchSchema,
  sort_by: z
    .enum(['sort_order', 'name', 'created_at'])
    .optional()
    .catch(undefined),
  sort_order: z.enum(['asc', 'desc']).optional().catch('asc'),
})

export type ProductFilters = z.infer<typeof productFiltersSchema>
