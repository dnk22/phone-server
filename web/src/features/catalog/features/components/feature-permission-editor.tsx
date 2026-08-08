import { type Control } from 'react-hook-form'
import {
  FormControl,
  FormField,
  FormItem,
  FormMessage,
} from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import { Switch } from '@/components/ui/switch'
import { Textarea } from '@/components/ui/textarea'
import { type FeatureFormValues } from '../schemas/feature-form-schema'

export function FeaturePermissionEditor({
  control,
  permissions,
}: {
  control: Control<FeatureFormValues>
  permissions: FeatureFormValues['permissions']
}) {
  return (
    <div className='max-h-[32rem] overflow-y-auto border'>
      <div className='sticky top-0 z-10 hidden grid-cols-[minmax(11rem,1fr)_minmax(12rem,1fr)_minmax(16rem,2fr)_7rem] gap-3 border-b bg-background p-3 text-sm font-medium md:grid'>
        <span>Code</span>
        <span>Tên quyền</span>
        <span>Mô tả</span>
        <span>Hoạt động</span>
      </div>
      <div className='divide-y'>
        {permissions.map((permission, index) => (
          <div
            key={permission.code}
            className='grid gap-3 p-3 md:grid-cols-[minmax(11rem,1fr)_minmax(12rem,1fr)_minmax(16rem,2fr)_7rem] md:items-start'
          >
            <div className='min-w-0'>
              <span className='mb-1 block text-xs font-medium md:hidden'>
                Code
              </span>
              <p className='pt-2 font-mono text-xs break-all'>
                {permission.code}
              </p>
            </div>
            <FormField
              control={control}
              name={`permissions.${index}.name`}
              render={({ field }) => (
                <FormItem>
                  <span className='text-xs font-medium md:hidden'>
                    Tên quyền
                  </span>
                  <FormControl>
                    <Input {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
            <FormField
              control={control}
              name={`permissions.${index}.description`}
              render={({ field }) => (
                <FormItem>
                  <span className='text-xs font-medium md:hidden'>Mô tả</span>
                  <FormControl>
                    <Textarea className='min-h-10 resize-y' {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
            <FormField
              control={control}
              name={`permissions.${index}.is_active`}
              render={({ field }) => (
                <FormItem>
                  <span className='mb-2 block text-xs font-medium md:hidden'>
                    Hoạt động
                  </span>
                  <FormControl>
                    <Switch
                      checked={field.value}
                      onCheckedChange={field.onChange}
                    />
                  </FormControl>
                </FormItem>
              )}
            />
          </div>
        ))}
        {!permissions.length ? (
          <p className='p-6 text-center text-sm text-muted-foreground'>
            Tính năng chưa có quyền.
          </p>
        ) : null}
      </div>
    </div>
  )
}
