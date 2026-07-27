# Live Supabase Verification Status

**Decision: SKIPPED — manual non-production setup required.**

The live-verification gate was checked on 2026-07-22:

- `.env` does not exist.
- `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` are not present in the process environment.
- No non-production Supabase target can be confirmed.
- No database safety/ownership confirmation can be made.
- No credential-bearing tooling was configured.

Therefore schema application, seed execution, RPC inspection, and live A1 requests were not run.
This is an environment limitation, not an application failure, and no credential value was printed
or requested.

## Safe manual path

1. Create or identify a disposable development/test Supabase project and confirm it contains no
   unrelated important data.
2. Copy `.env.example` to `.env` and set only server-side values. Keep `.env` ignored.
3. Run `backend/supabase/schema.sql`, then `backend/supabase/seed.sql` in the Supabase SQL editor.
4. Verify the 15 tables, deterministic seed rows, nullable assessment reason, RPC names, and
   identity sequences.
5. Start FastAPI and execute the controlled cases in `docs/evidence/demo-script.md` and
   `docs/database-readiness.md`.
6. Capture only non-sensitive evidence and remove temporary verification records where safe.

Do not use production credentials, print keys, reset unrelated tables, or mark this document as live
verified without actual PostgreSQL results.
