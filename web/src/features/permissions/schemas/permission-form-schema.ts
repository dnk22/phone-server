import { z } from 'zod'

export const permissionFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Tên quyền là bắt buộc.')
    .max(150, 'Tên quyền tối đa 150 ký tự.'),
  description: z.string().trim().max(2000, 'Mô tả tối đa 2000 ký tự.'),
  product_id: z.string().min(1, 'Sản phẩm là bắt buộc.'),
  is_active: z.boolean(),
})

export type PermissionFormValues = z.infer<typeof permissionFormSchema>
