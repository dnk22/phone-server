import { z } from 'zod'

const permissionSchema = z.object({
  code: z.string(),
  name: z.string().trim().min(1).max(150),
  description: z.string().trim().max(2000),
  is_active: z.boolean(),
})

export const featureFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Tên tính năng là bắt buộc.')
    .max(150, 'Tên tính năng tối đa 150 ký tự.'),
  description: z.string().trim().max(2000, 'Mô tả tối đa 2000 ký tự.'),
  is_active: z.boolean(),
  permissions: z.array(permissionSchema),
})

export type FeatureFormValues = z.infer<typeof featureFormSchema>
