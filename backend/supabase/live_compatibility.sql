-- SmartFleet live-project compatibility repair.
-- Run in the Supabase SQL Editor as a project owner AFTER schema.sql and seed.sql.
-- This script is idempotent. It deliberately grants nothing to anon/authenticated.

BEGIN;

-- Older deployments may have inherited nullable compatibility columns when
-- public.customers was renamed to public.profiles.
UPDATE public.profiles
SET email = 'legacy-customer-' || customer_id::text || '@invalid.smartfleet.local',
    updated_at = NOW()
WHERE email IS NULL OR btrim(email) = '';

UPDATE public.profiles
SET password_hash = repeat('0', 64),
    updated_at = NOW()
WHERE password_hash IS NULL OR btrim(password_hash) = '';

-- The backend is a trusted server process. Its Supabase credential must resolve
-- to service_role; public browser roles must not receive these table grants.
GRANT USAGE ON SCHEMA public TO service_role;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO service_role;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO service_role;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT ALL PRIVILEGES ON TABLES TO service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT ALL PRIVILEGES ON SEQUENCES TO service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT EXECUTE ON FUNCTIONS TO service_role;

COMMIT;

-- Read-only verification output.
SELECT
    COUNT(*) FILTER (WHERE email IS NULL OR btrim(email) = '') AS profiles_missing_email,
    COUNT(*) FILTER (WHERE password_hash IS NULL OR btrim(password_hash) = '') AS profiles_missing_password_hash
FROM public.profiles;

SELECT
    table_name,
    privilege_type
FROM information_schema.role_table_grants
WHERE grantee = 'service_role'
  AND table_schema = 'public'
  AND table_name IN (
      'profiles',
      'orders',
      'payments',
      'dispatch_assignments',
      'shipments',
      'trackings',
      'proof_of_deliveries'
  )
ORDER BY table_name, privilege_type;
