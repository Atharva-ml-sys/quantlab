"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { authConfigured, supabase } from "@/lib/supabase";

const AuthContext = createContext(null);

/** { user, ready, expired, logout, expireSession } — user is null when logged out. */
export function useAuth() {
  return useContext(AuthContext);
}

export default function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  // False until the stored session (if any) has been restored.
  const [ready, setReady] = useState(!authConfigured);
  // True when the backend turned the session down, so the login form can say why.
  const [expired, setExpired] = useState(false);

  useEffect(() => {
    if (!supabase) return;
    // Also fires once on subscribe, with the session restored from storage.
    const { data } = supabase.auth.onAuthStateChange((_event, session) => {
      setUser(session?.user ?? null);
      if (session) setExpired(false);
      setReady(true);
    });
    return () => data.subscription.unsubscribe();
  }, []);

  // "local" signs out this browser only, and works even when offline.
  const logout = useCallback(() => supabase?.auth.signOut({ scope: "local" }), []);

  const expireSession = useCallback(() => {
    setExpired(true);
    return logout();
  }, [logout]);

  const value = useMemo(
    () => ({ user, ready, expired, logout, expireSession }),
    [user, ready, expired, logout, expireSession]
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
