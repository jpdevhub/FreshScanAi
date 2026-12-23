create table if not exists public.scan_cache (
    id         uuid primary key default gen_random_uuid(),
    phash      bit(64) not null unique,
    result     jsonb not null,
    created_at timestamptz not null default now()
);

create index if not exists scan_cache_created_at_idx
    on public.scan_cache (created_at);

-- No policies: only the service role can access this table
alter table public.scan_cache enable row level security;

-- Closest entry within max_distance, ignoring entries older than 7 days
create or replace function public.match_scan_cache(query_phash text, max_distance int default 4)
returns jsonb
language sql stable
as $$
    select result
    from (
        select result, created_at,
               length(replace((phash # query_phash::bit(64))::text, '0', '')) as distance
        from public.scan_cache
        where created_at > now() - interval '7 days'
    ) c
    where distance <= max_distance
    order by distance, created_at desc
    limit 1;
$$;

-- Auto-expire old entries on each write
create or replace function public.purge_scan_cache()
returns trigger
language plpgsql
as $$
begin
    delete from public.scan_cache where created_at <= now() - interval '7 days';
    return null;
end;
$$;

drop trigger if exists scan_cache_purge on public.scan_cache;
create trigger scan_cache_purge
    before insert on public.scan_cache
    for each statement execute function public.purge_scan_cache();