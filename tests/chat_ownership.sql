-- Run only in a fresh disposable PostgreSQL database with psql -v ON_ERROR_STOP=1.
create role anon;
create role authenticated;
create schema auth;
create table auth.users(id uuid primary key);
\ir ../supabase/migrations/20261216190000_chat_ownership.sql
insert into auth.users values ('00000000-0000-0000-0000-000000000001'),('00000000-0000-0000-0000-000000000002');
insert into hvac.chat_sessions (id,user_id) select id,id from hvac.owners;
insert into hvac.chat_messages(id,session_id,role,content) select id,id,'assistant','test' from hvac.owners;
insert into hvac.chat_message_evidence select id,'[]'::json from hvac.owners;
delete from auth.users where id='00000000-0000-0000-0000-000000000001';
do $$
begin
assert (select count(*) from hvac.owners)=1;
assert (select count(*) from hvac.chat_sessions)=1;
assert (select count(*) from hvac.chat_messages)=1;
assert (select count(*) from hvac.chat_message_evidence)=1;
assert (select message_id from hvac.chat_message_evidence)='00000000-0000-0000-0000-000000000002';
assert not has_schema_privilege('authenticated','hvac','usage');
assert not has_table_privilege('anon','hvac.chat_messages','select');
end $$;
