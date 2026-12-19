# KemuLn ↔ OutFera Data Contract

## 1. Authentication

- Method: Email + Password via Supabase Auth.
- Client: OutFera uses `supabase-py`; KemuLn Web uses `@supabase/ssr`.
- Session persistence: OutFera stores the **refresh token** in OS keyring (Linux: libsecret).
  OutFera must auto-refresh session on startup. Users must not be forced to log in repeatedly.
- Unauthenticated behavior: OutFera works as a normal browser. No sync occurs.

## 2. Tables

### 2.1 `public.history`

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK, default gen_random_uuid() |
| user_id | uuid | FK → auth.users(id), ON DELETE CASCADE |
| url | text | required |
| title | text | nullable |
| visited_at | timestamptz | required, ISO 8601 UTC |
| created_at | timestamptz | default now() |

Retention: rows older than **30 days** (by `visited_at`) are deleted automatically via pg_cron.

### 2.2 `public.vault`

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK, default gen_random_uuid() |
| user_id | uuid | FK → auth.users(id), ON DELETE CASCADE |
| site | text | required |
| username | text | nullable |
| encrypted_password | text | required, base64(AES-GCM ciphertext) |
| iv | text | required, base64(12-byte nonce) |
| created_at | timestamptz | default now() |
| updated_at | timestamptz | default now(), updated by trigger |

E2EE rule: KemuLn Web **never** reads `encrypted_password` or `iv`.
Only OutFera performs encryption/decryption.

## 3. Payload Formats

- `encrypted_password`: base64-encoded AES-GCM ciphertext (includes auth tag).
- `iv`: base64-encoded 12-byte nonce.
- `visited_at`: ISO 8601 UTC string (e.g. `2026-12-19T03:00:00Z`).

## 4. Row Level Security

Both tables have RLS enabled. Policy: `auth.uid() = user_id` for ALL operations.

## 5. What KemuLn Web Does NOT Do

- Does not decrypt or display passwords.
- Does not manage master password.
- Password-related settings are only available in OutFera native settings.
