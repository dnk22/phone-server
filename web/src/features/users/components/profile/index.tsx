import { Loader2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Form } from '@/components/ui/form'
import { getUserDisplayName } from '../../utils/user-formatters'
import { ProfileActions } from './components/profile-actions'
import { ProfileHeader } from './components/profile-header'
import { ProfileSkeleton } from './components/profile-skeleton'
import { UserProductsSection } from './components/user-products-section'
import { UserAccountInformationSection } from './user-account-information-section'
import { useUserProfileForm } from './hooks/use-user-profile-form'
import {
  type UserProfileMode,
  type UserProfilePageProps,
} from './types/user-profile.types'
import { getUserProfileLoadErrorMessage } from './utils/profile-errors'

export type { UserProfileMode }

export function UserProfilePage({
  mode,
  user,
  subscriptions = [],
  isLoading = false,
  loadError,
  isProductsLoading = false,
  isProductsError = false,
  isSubmitting = false,
  isStatusPending = false,
  isSelf = false,
  onSubmit,
  onCancel,
  onBack,
  onEdit,
  onToggleStatus,
}: UserProfilePageProps) {
  const isCreate = mode === 'create'
  const isView = mode === 'view'
  const isEdit = mode === 'edit'
  const title = getProfileTitle(mode, user)
  const description = getProfileDescription(mode)
  const { form, submit, isPasswordTouched } = useUserProfileForm({
    mode,
    user,
    onSubmit,
  })

  if (isLoading) {
    return (
      <div className='space-y-4'>
        <ProfileHeader title={title} description={description} />
        <ProfileSkeleton />
      </div>
    )
  }

  if (!isCreate && !user) {
    return (
      <div className='space-y-4'>
        <ProfileHeader title={title} description={description} />
        <Card className='rounded-none'>
          <CardContent className='text-sm text-muted-foreground'>
            {getUserProfileLoadErrorMessage(loadError)}
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className='space-y-4'>
      <ProfileHeader
        title={title}
        description={description}
        actions={
          isView ? (
            <ProfileActions
              user={user}
              isStatusPending={isStatusPending}
              isSelf={isSelf}
              onBack={onBack}
              onEdit={onEdit}
              onToggleStatus={onToggleStatus}
            />
          ) : null
        }
      />

      {isView ? (
        <>
          <UserAccountInformationSection mode='view' user={user} />
          <UserProductsSection
            subscriptions={subscriptions}
            isLoading={isProductsLoading}
            isError={isProductsError}
          />
        </>
      ) : (
        <Form {...form}>
          <form
            id='user-profile-form'
            onSubmit={form.handleSubmit(submit)}
            className='space-y-4'
          >
            <UserAccountInformationSection
              mode={mode}
              control={form.control}
              user={user}
              isPasswordTouched={isPasswordTouched}
            />
            {isEdit ? (
              <UserProductsSection
                subscriptions={subscriptions}
                isLoading={isProductsLoading}
                isError={isProductsError}
              />
            ) : null}
            {form.formState.errors.root?.message ? (
              <p className='text-sm font-medium text-destructive'>
                {form.formState.errors.root.message}
              </p>
            ) : null}
            <div className='flex flex-col-reverse gap-2 sm:flex-row sm:justify-end'>
              <Button type='button' variant='outline' onClick={onCancel}>
                Cancel
              </Button>
              <Button
                type='submit'
                form='user-profile-form'
                disabled={isSubmitting}
              >
                {isSubmitting ? <Loader2 className='animate-spin' /> : null}
                {isCreate ? 'Create user' : 'Save changes'}
              </Button>
            </div>
          </form>
        </Form>
      )}
    </div>
  )
}

function getProfileTitle(
  mode: UserProfileMode,
  user: UserProfilePageProps['user']
) {
  if (mode === 'create') return 'Add New User'
  if (mode === 'edit') return 'Edit User'
  return user ? getUserDisplayName(user) : 'User Detail'
}

function getProfileDescription(mode: UserProfileMode) {
  if (mode === 'create') return 'Create new user here.'
  if (mode === 'edit') return 'Update the user here.'
  return 'View user account details.'
}
