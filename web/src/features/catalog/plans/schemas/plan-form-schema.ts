import { z } from 'zod'

export const planFormSchema = z
  .object({
    product_code: z.string().min(1, 'Sản phẩm là bắt buộc.'),
    code: z
      .string()
      .trim()
      .min(2, 'Code tối thiểu 2 ký tự.')
      .max(100, 'Code tối đa 100 ký tự.'),
    name: z
      .string()
      .trim()
      .min(1, 'Tên gói là bắt buộc.')
      .max(150, 'Tên gói tối đa 150 ký tự.'),
    description: z.string().trim().max(2000, 'Mô tả tối đa 2000 ký tự.'),
    is_default: z.boolean(),
    is_paid: z.boolean(),
    duration_value: z.number().int().positive().nullable(),
    duration_unit: z.enum(['day', 'week', 'month', 'year']).nullable(),
    price_amount: z.number().int().min(0, 'Giá không được âm.'),
    currency: z.string().trim().length(3, 'Mã tiền tệ phải có 3 ký tự.'),
    is_active: z.boolean(),
    sort_order: z.number().int('Thứ tự phải là số nguyên.'),
    permission_codes: z.array(z.string()),
  })
  .superRefine((values, context) => {
    if ((values.duration_value === null) !== (values.duration_unit === null)) {
      context.addIssue({
        code: 'custom',
        message: 'Thời hạn và đơn vị phải được nhập cùng nhau.',
        path: ['duration_value'],
      })
    }
  })

export type PlanFormValues = z.infer<typeof planFormSchema>
