# Supabase Auth rollout

The browser signs in directly with Supabase. Flask uses the project's asymmetric public signing keys and checks the authenticated role, audience, issuer, expiry, subject and local owner. Each protected request also requires a non-null `auth.users.email_confirmed_at`. The Flask database role needs read access to `id` and `email_confirmed_at` on that table. It also needs read access to `auth.sessions.id` and `auth.sessions.user_id`. Every request checks that the signed session ID still belongs to the signed user. After successful local logout, all tokens for that session fail immediately. Other devices keep their own sessions. Each chat query also checks ownership. The application stores no passwords or password hashes in the new schema. Only new signups receive owner records. Existing accounts and history are not transferred.

## Before enabling browser access

1. Confirm the frontend project URL, Flask `SUPABASE_URL`, database connection and function deployment target refer to the same dedicated project. Use separate staging and production projects. Confirm that `/auth/v1/.well-known/jwks.json` publishes an ES256 or RS256 key and that new tokens use it. Never put a signing secret or elevated database key into a Vite variable.
2. Block the retired Flask login and account paths at ingress during the transition. Restrict the old public tables before releasing a browser key. Verify the legacy isolation below in each environment. The new schema cannot protect existing public tables. Keep legacy records offline. Do not publish the private `hvac` schema through the Data API.
3. Apply [the migration](../supabase/migrations/20261216190000_chat_ownership.sql) before accepting signups. It creates a trigger on new Auth accounts. Run it in a transaction and check the migration history first. It never copies legacy data. Flask currently assumes a table-owning database role. The new tables have RLS enabled with no browser policies. Per-user database policies and a restricted Flask role remain a separate readiness task.
4. Enable email signup and confirmation, disable anonymous sign-ins, configure SMTP, set a minimum of eight characters and require the current password for normal password changes. Enable secure email changes requiring both addresses to confirm. Set Site URL to the frontend origin and allowlist the exact paths `/verified` and `/reset-password` there. PKCE links require the requesting browser.
5. Set `FRONTEND_URL` in both Flask and the Edge Function environment to the exact frontend origin without a trailing slash. Deploy `supabase/functions/delete-account` with the checked-in function configuration. The function manually calls Auth to verify the caller and requires a new password sign-in for the same UUID. Ensure the server runtime supplies SUPABASE_URL, SUPABASE_ANON_KEY and SUPABASE_SERVICE_ROLE_KEY. Never log request bodies. Deletion is irreversible.
6. Deploy Flask and React together after verifying both builds. CI deploys pushes to main. Keep registration closed until the checklist below passes.

## Legacy isolation

On 2026-12-16, project `skpasjtkfzcdejplrhyz` applied the following isolation in a single transaction. A separate check confirmed RLS on all three tables and no effective table or column privileges for either `anon` or `authenticated`. The absence of browser policies is intentional. Row counts were unchanged. The table owner retains access, so keep the legacy Flask endpoints blocked.

Run only after confirming these tables belong to the retired app. This removes browser access without deleting rows. Check for additional grants, views and any legacy citation tables too.

```sql
begin;
revoke all on public.users, public.chat_sessions, public.chat_messages
    from public, anon, authenticated;
alter table public.users enable row level security;
alter table public.chat_sessions enable row level security;
alter table public.chat_messages enable row level security;
commit;
```

## Database test

Run `psql -v ON_ERROR_STOP=1 -f tests/chat_ownership.sql` only in a disposable empty PostgreSQL database. It creates stub Auth tables and roles and verifies provisioning, private access and deletion with two owners. Never run this test against a Supabase project.

## Staging acceptance

- Run `TESTING=True python -m pytest tests/ -v`. In the frontend run `npm ci`, `npm run lint` and `npm run build`.
- Confirm old account routes return 404 and the Data API cannot read old or new private data. Register two disposable accounts through real inboxes. Before opening either verification email, confirm password login fails and chat remains inaccessible. After confirmation, verify initial histories are empty, including for a legacy email.
- Sign in on two devices. A failed password change or a reset request alone must leave both sessions active. After a successful password change or completed reset, the app requests global sign-out. Confirm both old access tokens and the recovery token receive `401` from Flask. Verify a fresh sign-in succeeds. If global sign-out fails, retry it without submitting the password again.
- Test refresh, logout, recovery, expired and reused links, both email approvals, wrong current password, and account switching. Open a private manual while signed out and verify the correct return path. Confirm another user cannot continue, read, delete or sign links for that chat.
- Confirm deletion rejects incorrect proof and removes only the intended user's sessions, messages and evidence. Check that an old token is rejected. Previously issued PDF URLs may remain valid until their original expiry.
- If checks fail, block traffic and keep the old routes disabled. Roll back only to an authenticated build compatible with the new schema or stay in maintenance mode. Keep the schema and records for investigation. Do not reverse deletions through a code rollback. Rehearse this in staging before marking production readiness items complete.
