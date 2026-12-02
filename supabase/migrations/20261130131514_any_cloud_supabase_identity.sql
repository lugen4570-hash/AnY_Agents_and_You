-- Use one identity namespace for all verified Supabase Auth users.
create or replace function any_cloud.login(p_provider text, p_subject text, p_install uuid, p_label text, p_token text default null)
returns jsonb language plpgsql set search_path = '' as $$
declare
  account_id uuid;
  cap integer;
  token text := coalesce(p_token, gen_random_uuid()::text || gen_random_uuid()::text);
begin
  if p_provider not in ('wechat-test', 'phone', 'phone-test', 'supabase') or p_subject is null or
     (p_provider = 'supabase' and p_subject !~* '^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$') or
     p_install is null or coalesce(length(trim(p_label)), 0) not between 1 and 60 then
    return '{"error":"invalid_request"}';
  end if;
  perform pg_advisory_xact_lock(hashtextextended(p_provider || ':' || p_subject, 0));
  select account into account_id from any_cloud.identities where provider = p_provider and subject = p_subject;
  if not found then
    insert into any_cloud.accounts(policy_version) values ('2026-11-test') returning id into account_id;
    insert into any_cloud.identities values (p_provider, p_subject, account_id);
  end if;

  select device_limit into cap from any_cloud.accounts where id = account_id for update;
  if (select count(*) from any_cloud.devices
      where account = account_id and installation <> p_install
        and revoked_at is null and expires_at > now()) >= cap then
    return jsonb_build_object('error', 'device_limit', 'limit', cap);
  end if;

  insert into any_cloud.devices(account, installation, label, token_hash)
    values (account_id, p_install, trim(p_label), any_cloud.digest(token))
    on conflict (account, installation) do update
    set label = excluded.label, token_hash = excluded.token_hash, notification_topic = excluded.notification_topic,
        last_seen = now(), expires_at = excluded.expires_at, revoked_at = null;
  return jsonb_build_object('token', token, 'account', account_id);
end
$$;
