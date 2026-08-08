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

export const featureFiltersSchema = z.object({
  page: z.coerce.number().int().min(1).optional().catch(1),
  page_size: z.coerce.number().int().min(1).max(100).optional().catch(20),
  search: z.string().optional().catch(''),
  product_code: z.string().optional().catch(undefined),
  is_active: booleanSearchSchema,
  sort_by: z.enum(['name', 'created_at']).optional().catch(undefined),
  sort_order: z.enum(['asc', 'desc']).optional().catch(undefined),
})

export type FeatureFilters = z.infer<typeof featureFiltersSchema>
