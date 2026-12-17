-- Apply in the same project as Supabase Auth. Never import legacy public.* data.
create schema hvac;
revoke all on schema hvac from public, anon, authenticated;
create table hvac.owners (
    id uuid primary key references auth.users(id) on delete cascade
);
create table hvac.chat_sessions (
    id uuid primary key,
    user_id uuid not null references hvac.owners(id) on delete cascade,
    title text,
    created_at timestamp not null default timezone('utc', now()),
    updated_at timestamp not null default timezone('utc', now())
);
create index chat_sessions_by_owner on hvac.chat_sessions(user_id, updated_at desc);
create table hvac.chat_messages (
    id uuid primary key,
    session_id uuid not null references hvac.chat_sessions(id) on delete cascade,
    role text not null,
    content text not null,
    token_prompt integer,
    token_completion integer,
    token_total integer,
    cost_usd numeric(10,6),
    created_at timestamp not null default timezone('utc', now())
);
create index chat_messages_by_session on hvac.chat_messages(session_id, created_at);
create table hvac.chat_message_evidence (
    message_id uuid primary key references hvac.chat_messages(id) on delete cascade,
    passages json not null
);
revoke all on all tables in schema hvac from public, anon, authenticated;
alter table hvac.owners enable row level security;
alter table hvac.chat_sessions enable row level security;
alter table hvac.chat_messages enable row level security;
alter table hvac.chat_message_evidence enable row level security;

-- No browser policies. The existing server connection is the table owner.
create function hvac.provision_owner() returns trigger
language plpgsql security definer set search_path = ''
as $$
begin
    insert into hvac.owners(id) values (new.id);
    return new;
end;
$$;
revoke all on function hvac.provision_owner() from public, anon, authenticated;
create trigger provision_hvac_owner after insert on auth.users
    for each row execute function hvac.provision_owner();
