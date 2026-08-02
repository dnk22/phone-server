import { z } from 'zod'

export const forgotPasswordSchema = z.object({
  email: z.email({
    error: (iss) => (iss.input === '' ? 'Please enter your email.' : undefined),
  }),
})

export type ForgotPasswordFormValues = z.infer<typeof forgotPasswordSchema>
