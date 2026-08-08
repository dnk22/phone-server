import { Link } from '@tanstack/react-router'
import { Button } from '@/components/ui/button'

export function PublicLanding() {
  return (
    <main className='flex min-h-svh items-center justify-center px-6'>
      <div className='max-w-lg text-center'>
        <h1 className='text-3xl font-semibold'>Phone Server</h1>
        <p className='mt-3 text-muted-foreground'>
          Sign in to access your available products and management tools.
        </p>
        <Button asChild className='mt-6'>
          <Link to='/sign-in'>Sign in</Link>
        </Button>
      </div>
    </main>
  )
}
