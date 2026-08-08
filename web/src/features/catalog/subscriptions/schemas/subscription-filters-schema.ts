import { z } from 'zod'

export const subscriptionFiltersSchema = z.object({
  page: z.coerce.number().int().min(1).optional().catch(1),
  page_size: z.coerce.number().int().min(1).max(100).optional().catch(20),
  search: z.string().optional().catch(''),
  sort_by: z.enum(['full_name', 'email']).optional().catch(undefined),
  sort_order: z.enum(['asc', 'desc']).optional().catch(undefined),
})

export type SubscriptionFilters = z.infer<typeof subscriptionFiltersSchema>
