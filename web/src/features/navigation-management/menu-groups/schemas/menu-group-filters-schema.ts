import { z } from 'zod'

export const menuGroupFiltersSchema = z.object({
  page: z.coerce.number().int().min(1).optional().catch(1),
  page_size: z.coerce.number().int().min(1).max(100).optional().catch(20),
  search: z.string().optional().catch(''),
})

export type MenuGroupFilters = z.infer<typeof menuGroupFiltersSchema>
