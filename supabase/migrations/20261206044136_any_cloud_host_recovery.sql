create table any_cloud.host_security (
  account uuid primary key references any_cloud.accounts(id) on delete cascade,
  epoch bigint not null default 0,
  approval_hash text not null,
  recovery_hash text not null
);
create table any_cloud.execution_hosts (
  account uuid not null references any_cloud.host_security(account) on delete cascade,
  id text not null,
  secret_hash text not null unique,
  primary key (account, id)
);
alter table any_cloud.host_security enable row level security;
alter table any_cloud.execution_hosts enable row level security;
revoke all on any_cloud.host_security, any_cloud.execution_hosts from public, anon, authenticated;

-- Called by the Edge Function only. An execution host can read its account's
-- epoch after cloud login credentials are revoked. That grant has no write action.
create function public.any_cloud_host_security(p_action text, p_token text, p_data jsonb)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  session any_cloud.devices;
  security any_cloud.host_security;
  host any_cloud.execution_hosts;
  host_id text := p_data->>'host';
  host_key text := p_data->>'host_key';
  new_approval text := p_data->>'new_approval';
  new_recovery text := p_data->>'new_recovery';
  bootstrap boolean := false;
  recover_subject text := p_data->>'subject';
  current_account uuid;
begin
  if p_action = 'poll' then
    select * into host from any_cloud.execution_hosts
      where id = host_id and secret_hash = any_cloud.digest(host_key);
    if not found then return '{"error":"host_denied"}'; end if;
    select * into security from any_cloud.host_security where account = host.account;
    return jsonb_build_object('account', security.account, 'epoch', security.epoch);
  end if;

  if p_action = 'recover_login' then
    if coalesce(recover_subject, '') !~* '^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$'
       or coalesce(p_data->>'installation', '') !~* '^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$'
       or coalesce(length(trim(p_data->>'name')), 0) not between 1 and 60 then
      return '{"error":"invalid_request"}';
    end if;
    perform pg_advisory_xact_lock(hashtextextended('supabase:' || recover_subject, 0));
    select account into current_account from any_cloud.identities where provider = 'supabase' and subject = recover_subject;
    if not found then return '{"error":"recovery_denied"}'; end if;
    perform 1 from any_cloud.accounts where id = current_account for update;
  else
    select * into session from any_cloud.devices where token_hash = any_cloud.digest(p_token);
    if not found then return '{"error":"signed_out"}'; end if;
    perform 1 from any_cloud.accounts where id = session.account for update;
    select * into session from any_cloud.devices
      where token_hash = any_cloud.digest(p_token) and revoked_at is null and expires_at > now();
    if not found then return '{"error":"signed_out"}'; end if;
    current_account := session.account;
  end if;
  select * into security from any_cloud.host_security where account = current_account;

  if p_action in ('recover', 'recover_login') then
    if security.recovery_hash is null or security.recovery_hash is distinct from any_cloud.digest(p_data->>'recovery') then
      return '{"error":"recovery_denied"}';
    end if;
    if coalesce(new_approval, '') !~ '^[a-f0-9]{64}$' or coalesce(new_recovery, '') !~ '^[a-f0-9]{64}$'
        or new_approval = new_recovery
        or any_cloud.digest(new_recovery) in (security.recovery_hash, security.approval_hash)
        or any_cloud.digest(new_approval) in (security.recovery_hash, security.approval_hash) then
      return '{"error":"invalid_request"}';
    end if;
    update any_cloud.host_security set epoch = epoch + 1,
      approval_hash = any_cloud.digest(new_approval), recovery_hash = any_cloud.digest(new_recovery)
      where account = current_account returning * into security;
    update any_cloud.devices set revoked_at = now() where account = current_account
      and (p_action = 'recover_login' or installation <> session.installation) and revoked_at is null;
    if p_action = 'recover_login' then
      return any_cloud.login('supabase', recover_subject, (p_data->>'installation')::uuid, p_data->>'name')
        || jsonb_build_object('epoch', security.epoch);
    end if;
    return jsonb_build_object('account', current_account, 'epoch', security.epoch);
  end if;

  if p_action <> 'bind' or coalesce(host_id, '') !~ '^host_[a-f0-9]{24}$'
      or coalesce(host_key, '') !~ '^[a-f0-9]{64}$' then return '{"error":"invalid_request"}'; end if;
  select * into host from any_cloud.execution_hosts where account = session.account and id = host_id;
  if found and host.secret_hash = any_cloud.digest(host_key) then
    bootstrap := security.epoch = 0 and security.approval_hash = any_cloud.digest(new_approval)
      and security.recovery_hash = any_cloud.digest(new_recovery);
    return jsonb_build_object('account', session.account, 'epoch', security.epoch, 'bootstrap', coalesce(bootstrap, false));
  end if;
  if security.account is null then
    if coalesce(new_approval, '') !~ '^[a-f0-9]{64}$' or coalesce(new_recovery, '') !~ '^[a-f0-9]{64}$'
        or new_approval = new_recovery then
      return '{"error":"invalid_request"}';
    end if;
    insert into any_cloud.host_security(account, approval_hash, recovery_hash)
      values (session.account, any_cloud.digest(new_approval), any_cloud.digest(new_recovery)) returning * into security;
    bootstrap := true;
  elsif security.approval_hash is distinct from any_cloud.digest(p_data->>'approval') then
    return '{"error":"approval_required"}';
  end if;
  insert into any_cloud.execution_hosts(account, id, secret_hash) values (session.account, host_id, any_cloud.digest(host_key))
    on conflict (account, id) do update set secret_hash = excluded.secret_hash;
  return jsonb_build_object('account', session.account, 'epoch', security.epoch, 'bootstrap', bootstrap);
end
$$;
revoke all on function public.any_cloud_host_security(text, text, jsonb) from public, anon, authenticated;
grant execute on function public.any_cloud_host_security(text, text, jsonb) to service_role;
