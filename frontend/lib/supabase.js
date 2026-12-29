import { createClient } from "@supabase/supabase-js";

const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

export const authConfigured = Boolean(url && key);

// Used for auth only: all data goes through the FastAPI backend. Null during
// server rendering (sessions live in the browser) and when the env vars are
// missing, so the public Backtest tab still works without them.
export const supabase =
  authConfigured && typeof window !== "undefined" ? createClient(url, key) : null;

/** The logged-in user's access token (refreshed if it expired), or null. */
export async function getAccessToken() {
  if (!supabase) return null;
  const { data, error } = await supabase.auth.getSession();
  if (error) throw error;
  return data.session?.access_token ?? null;
}
