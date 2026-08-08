import { Main } from '@/components/layout/Main'

export function NoAvailableModules() {
  return (
    <Main className='flex min-h-[50vh] items-center justify-center'>
      <div className='text-center'>
        <h1 className='text-xl font-semibold'>No available modules</h1>
        <p className='mt-2 text-sm text-muted-foreground'>
          Your account does not currently have access to a CMS module.
        </p>
      </div>
    </Main>
  )
}
