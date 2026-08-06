import { type Control } from 'react-hook-form'
import {
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'
import { Switch } from '@/components/ui/switch'
import { type UserFormValues } from '../../../schemas/user-form.schema'

type UserStatusSwitchFieldProps = {
  control: Control<UserFormValues>
}

export function UserStatusSwitchField({ control }: UserStatusSwitchFieldProps) {
  return (
    <FormField
      control={control}
      name='is_active'
      render={({ field }) => (
        <FormItem className='grid grid-cols-6 items-center space-y-0 gap-x-4 gap-y-1'>
          <FormLabel className='col-span-2 text-end'>Trạng thái</FormLabel>
          <FormControl>
            <Switch
              checked={field.value}
              onCheckedChange={field.onChange}
              className='col-span-4'
            />
          </FormControl>
          <FormMessage className='col-span-4 col-start-3' />
        </FormItem>
      )}
    />
  )
}
