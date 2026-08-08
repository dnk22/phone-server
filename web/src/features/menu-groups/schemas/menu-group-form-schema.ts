import { z } from 'zod'

export const menuGroupFormSchema = z.object({
  group_code: z.string().trim().min(1, 'Mã nhóm là bắt buộc.').max(100),
  group_name: z.string().trim().min(1, 'Tên nhóm là bắt buộc.').max(150),
})

export type MenuGroupFormValues = z.infer<typeof menuGroupFormSchema>
