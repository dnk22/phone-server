import { type Control } from 'react-hook-form'
import {
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import { PasswordInput } from '@/components/password-input'
import { type UserFormValues } from '../../../schemas/user-form.schema'

type UserAccountFormFieldsProps = {
  control: Control<UserFormValues>
  mode: 'create' | 'edit'
  isPasswordTouched?: boolean
}

export function UserAccountFormFields({
  control,
  mode,
  isPasswordTouched = false,
}: UserAccountFormFieldsProps) {
  const isCreate = mode === 'create'

  return (
    <div className='space-y-4'>
      <FormField
        control={control}
        name='email'
        render={({ field }) => (
          <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
            <FormLabel className='col-span-2 text-end'>Email</FormLabel>
            <FormControl>
              <Input
                placeholder='john.doe@gmail.com'
                className='col-span-4'
                readOnly={!isCreate}
                {...field}
              />
            </FormControl>
            <FormMessage className='col-span-4 col-start-3' />
          </FormItem>
        )}
      />
      <FormField
        control={control}
        name='username'
        render={({ field }) => (
          <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
            <FormLabel className='col-span-2 text-end'>Username</FormLabel>
            <FormControl>
              <Input
                placeholder='john_doe'
                className='col-span-4'
                {...field}
              />
            </FormControl>
            <FormMessage className='col-span-4 col-start-3' />
          </FormItem>
        )}
      />
      <FormField
        control={control}
        name='full_name'
        render={({ field }) => (
          <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
            <FormLabel className='col-span-2 text-end'>Họ tên</FormLabel>
            <FormControl>
              <Input
                placeholder='John Doe'
                className='col-span-4'
                autoComplete='off'
                {...field}
              />
            </FormControl>
            <FormMessage className='col-span-4 col-start-3' />
          </FormItem>
        )}
      />
      {isCreate ? (
        <>
          <FormField
            control={control}
            name='password'
            render={({ field }) => (
              <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
                <FormLabel className='col-span-2 text-end'>Password</FormLabel>
                <FormControl>
                  <PasswordInput
                    placeholder='e.g., S3cur3P@ssw0rd'
                    className='col-span-4'
                    {...field}
                  />
                </FormControl>
                <FormMessage className='col-span-4 col-start-3' />
              </FormItem>
            )}
          />
          <FormField
            control={control}
            name='confirm_password'
            render={({ field }) => (
              <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
                <FormLabel className='col-span-2 text-end'>
                  Confirm password
                </FormLabel>
                <FormControl>
                  <PasswordInput
                    disabled={!isPasswordTouched}
                    placeholder='e.g., S3cur3P@ssw0rd'
                    className='col-span-4'
                    {...field}
                  />
                </FormControl>
                <FormMessage className='col-span-4 col-start-3' />
              </FormItem>
            )}
          />
        </>
      ) : null}
    </div>
  )
}
