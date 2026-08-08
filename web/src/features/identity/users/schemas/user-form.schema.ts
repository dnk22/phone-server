import { z } from 'zod'

const optionalText = z.string().trim().transform((value) => value)

const username = z
  .string()
  .trim()
  .refine((value) => !value || value.length >= 3, {
    message: 'Username must be at least 3 characters long.',
  })
  .refine((value) => value.length <= 100, {
    message: 'Username must be at most 100 characters long.',
  })

const fullName = z
  .string()
  .trim()
  .refine((value) => value.length <= 255, {
    message: 'Full name must be at most 255 characters long.',
  })

export const createUserFormSchema = z
  .object({
    email: z.email({
      error: (iss) => (iss.input === '' ? 'Email is required.' : undefined),
    }),
    username,
    full_name: fullName,
    password: z
      .string()
      .trim()
      .min(8, 'Password must be at least 8 characters long.')
      .max(128, 'Password must be at most 128 characters long.'),
    confirm_password: z.string().trim(),
    is_active: z.boolean().default(true),
  })
  .refine(({ password, confirm_password }) => password === confirm_password, {
    message: "Passwords don't match.",
    path: ['confirm_password'],
  })

export const updateUserFormSchema = z.object({
  email: optionalText,
  username,
  full_name: fullName,
  password: z.string().optional().transform((value) => value ?? ''),
  confirm_password: z.string().optional().transform((value) => value ?? ''),
  is_active: z.boolean().default(true),
})

export type CreateUserFormValues = z.infer<typeof createUserFormSchema>
export type UserFormValues = CreateUserFormValues
export type UpdateUserFormValues = Pick<
  UserFormValues,
  'email' | 'username' | 'full_name' | 'is_active'
>
