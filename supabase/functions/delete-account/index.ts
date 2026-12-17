import { createClient } from 'npm:@supabase/supabase-js@2.120.1'

const origin = Deno.env.get('FRONTEND_URL') || 'http://localhost:5173'
const headers = {
  'Access-Control-Allow-Origin': origin,
  'Access-Control-Allow-Headers': 'authorization, apikey, x-client-info, content-type',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
  'Cache-Control': 'no-store',
}
const reply = (status: number, message: string) => Response.json({ message }, { status, headers })

Deno.serve(async request => {
  if (request.headers.get('origin') !== origin) return reply(403, 'Origin denied')
  if (request.method === 'OPTIONS') return new Response(null, { headers })
  if (request.method !== 'POST') return reply(405, 'Method not allowed')
  const token = request.headers.get('authorization')?.match(/^Bearer (\S+)$/i)?.[1]
  if (!token) return reply(401, 'Sign in again')

  try {
    const url = Deno.env.get('SUPABASE_URL')!
    const options = { auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false } }
    const client = createClient(url, Deno.env.get('SUPABASE_ANON_KEY')!, options)
    const { data: { user }, error } = await client.auth.getUser(token)
    if (error || !user?.email || user.is_anonymous) return reply(401, 'Sign in again')

    const body = await request.json().catch(() => null)
    if (body?.confirm !== 'DELETE' || typeof body.current_password !== 'string' ||
        !body.current_password || Object.keys(body).length !== 2) {
      return reply(400, 'Confirm deletion and supply your current password')
    }
    const proof = await client.auth.signInWithPassword({
      email: user.email, password: body.current_password,
    })
    if (proof.error || proof.data.user.id !== user.id) return reply(403, 'Verification failed')

    // Separate privileged client. Never accept a user ID from the request.
    const admin = createClient(url, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!, options).auth.admin
    const revoked = await admin.signOut(proof.data.session.access_token, 'global')
    if (revoked.error) return reply(503, 'Session revocation failed')
    const deleted = await admin.deleteUser(user.id)
    if (deleted.error) return reply(503, 'Deletion incomplete')
    return reply(200, 'Account deleted')
  } catch {
    return reply(503, 'Unable to confirm deletion')
  }
})
