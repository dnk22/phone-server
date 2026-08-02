import { z } from 'zod'

export const loginSchema = z.object({
  email: z.email({
    error: (iss) => (iss.input === '' ? 'Please enter your email.' : undefined),
  }),
  password: z.string().min(1, 'Please enter your password.'),
})

export type LoginFormValues = z.infer<typeof loginSchema>
