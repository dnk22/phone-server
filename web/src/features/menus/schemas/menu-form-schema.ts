import { z } from 'zod'

export const menuFormSchema = z.object({
  group_code: z.string(),
  parent_id: z.string(),
  product_code: z.string(),
  feature_code: z.string(),
  code: z.string().trim().min(2, 'Code tối thiểu 2 ký tự.').max(100),
  name: z.string().trim().min(1, 'Tên menu là bắt buộc.').max(150),
  path: z.string().trim().max(255),
  icon: z.string().trim().max(100),
  sort_order: z.number().int(),
  is_visible: z.boolean(),
  is_active: z.boolean(),
})
export type MenuFormValues = z.infer<typeof menuFormSchema>
