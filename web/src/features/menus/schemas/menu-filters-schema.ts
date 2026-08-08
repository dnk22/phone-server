import { z } from 'zod'

const bool = z
  .union([z.boolean(), z.enum(['true', 'false'])])
  .optional()
  .catch(undefined)
  .transform((value) =>
    value === 'true' ? true : value === 'false' ? false : value
  )
export const menuFiltersSchema = z.object({
  page: z.coerce.number().int().min(1).optional().catch(1),
  page_size: z.coerce.number().int().min(1).max(100).optional().catch(20),
  search: z.string().optional().catch(''),
  group_code: z.string().optional().catch(undefined),
  product_code: z.string().optional().catch(undefined),
  is_active: bool,
  is_visible: bool,
  sort_by: z
    .enum(['sort_order', 'name', 'created_at'])
    .optional()
    .catch(undefined),
  sort_order: z.enum(['asc', 'desc']).optional().catch(undefined),
})
export type MenuFilters = z.infer<typeof menuFiltersSchema>
