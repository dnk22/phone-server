import { z } from 'zod'

export const productFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Tên sản phẩm là bắt buộc.')
    .max(150, 'Tên sản phẩm tối đa 150 ký tự.'),
  description: z.string().trim().max(2000, 'Mô tả tối đa 2000 ký tự.'),
  is_active: z.boolean(),
  is_registration_enabled: z.boolean(),
  sort_order: z.number().int('Thứ tự phải là số nguyên.'),
})

export type ProductFormValues = z.infer<typeof productFormSchema>
