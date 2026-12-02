create table any_cloud.device_pairings (
  account uuid not null,
  issuer_installation uuid not null,
  issuer_token_hash text not null,
  code_hash text not null unique,
  expires_at timestamptz not null,
  primary key (account, issuer_installation),
  foreign key (account, issuer_installation)
    references any_cloud.devices (account, installation) on delete cascade
);
alter table any_cloud.device_pairings enable row level security;

create function public.any_cloud_device_pair(p_action text, p_token text, p_data jsonb)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  issuer any_cloud.devices;
  invitation any_cloud.device_pairings;
  code_hash_value text := any_cloud.digest(p_data->>'pairing');
  subject_id text := p_data->>'subject';
  installation_id uuid;
  result jsonb;
  expiry timestamptz;
begin
  if p_action = 'create' then
    select * into issuer from any_cloud.devices
      where token_hash = any_cloud.digest(p_token);
    if not found then return '{"error":"signed_out"}'; end if;
    perform 1 from any_cloud.accounts where id = issuer.account for update;
    select * into issuer from any_cloud.devices
      where token_hash = any_cloud.digest(p_token) and revoked_at is null and expires_at > clock_timestamp();
    if not found then return '{"error":"signed_out"}'; end if;
    if not exists(select from any_cloud.identities where account = issuer.account and provider = 'supabase') then
      return '{"error":"pair_account_unsupported"}';
    end if;
    expiry := clock_timestamp() + interval '10 minutes';
    insert into any_cloud.device_pairings (account, issuer_installation, issuer_token_hash, code_hash, expires_at)
      values (issuer.account, issuer.installation, issuer.token_hash, code_hash_value, expiry)
      on conflict (account, issuer_installation) do update
        set issuer_token_hash = excluded.issuer_token_hash, code_hash = excluded.code_hash,
            expires_at = excluded.expires_at;
    return jsonb_build_object('expires', expiry);
  end if;

  select * into invitation from any_cloud.device_pairings where code_hash = code_hash_value;
  if not found then return '{"error":"pair_expired"}'; end if;
  if p_action = 'claim' then
    -- Keep the same lock order as login, then recheck the invitation after
    -- locking the account shared with device login and revocation.
    perform pg_advisory_xact_lock(hashtextextended('supabase:' || subject_id, 0));
    perform 1 from any_cloud.accounts where id = invitation.account for update;
  end if;
  select * into invitation from any_cloud.device_pairings as pairing
    where pairing.code_hash = code_hash_value and pairing.expires_at > clock_timestamp()
    and exists(select from any_cloud.devices as device
      where device.account = pairing.account and device.installation = pairing.issuer_installation
      and device.token_hash = pairing.issuer_token_hash and device.revoked_at is null
      and device.expires_at > clock_timestamp());
  if not found then return '{"error":"pair_expired"}'; end if;
  if p_action = 'check' then return '{"ok":true}'; end if;
  if p_action <> 'claim' then return '{"error":"invalid_request"}'; end if;
  if not exists(select from any_cloud.identities
    where provider = 'supabase' and subject = subject_id and account = invitation.account) then
    return '{"error":"pair_account_mismatch"}';
  end if;
  installation_id := (p_data->>'installation')::uuid;
  if installation_id = invitation.issuer_installation then return '{"error":"pair_same_device"}'; end if;
  result := any_cloud.login('supabase', subject_id, installation_id, p_data->>'name');
  if result ? 'token' then
    delete from any_cloud.device_pairings where code_hash = code_hash_value;
  end if;
  return result;
end
$$;

revoke all on function public.any_cloud_device_pair(text,text,jsonb) from public, anon, authenticated;
grant execute on function public.any_cloud_device_pair(text,text,jsonb) to service_role;
