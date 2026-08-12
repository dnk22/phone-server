import { z } from 'zod'

export const videoDownloadSchema = z.object({
  url: z
    .string()
    .trim()
    .min(1, 'Vui lòng nhập URL video.')
    .url('URL không hợp lệ.')
    .refine(
      (value) => {
        try {
          return ['http:', 'https:'].includes(new URL(value).protocol)
        } catch {
          return false
        }
      },
      { message: 'URL phải sử dụng HTTP hoặc HTTPS.' }
    ),
})

export type VideoDownloadFormValues = z.infer<typeof videoDownloadSchema>
