"use client";

import { useState } from "react";
import { Loader2 } from "lucide-react";
import { useAuth } from "./AuthProvider";
import { authErrorMessage } from "@/lib/authErrors";
import { authConfigured, supabase } from "@/lib/supabase";

const MIN_PASSWORD = 6; // Supabase's default minimum

export default function AuthForm() {
  const { expired } = useAuth();
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);

  const isSignup = mode === "signup";

  const changeMode = (next) => {
    setMode(next);
    setError(null);
    setNotice(null);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setNotice(null);
    try {
      if (isSignup) {
        const { data, error: authError } = await supabase.auth.signUp({
          email,
          password,
          options: { emailRedirectTo: window.location.origin },
        });
        if (authError) {
          setError(authErrorMessage(authError));
        } else if (data.user?.identities?.length === 0) {
          // With email confirmation on, Supabase reports a registered email
          // as a success with no identities rather than as an error.
          setError(authErrorMessage({ code: "user_already_exists" }));
        } else if (!data.session) {
          setMode("login");
          setPassword("");
          setNotice(`Almost there: open the confirmation link sent to ${email}, then log in.`);
        }
      } else {
        const { error: authError } = await supabase.auth.signInWithPassword({ email, password });
        if (authError) setError(authErrorMessage(authError));
      }
      // On success AuthProvider sees the new session and this form unmounts.
    } catch (err) {
      setError(authErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-wrap">
      <div className="panel auth-panel">
        <div className={`auth-tabs ${mode}`}>
          {[["login", "Log in"], ["signup", "Sign up"]].map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={`auth-tab ${mode === key ? "active" : ""}`}
              aria-pressed={mode === key}
              disabled={loading}
              onClick={() => changeMode(key)}
            >
              {label}
            </button>
          ))}
        </div>

        <form className="auth-form" onSubmit={handleSubmit}>
          <div className="auth-heading" key={mode}>
            <h1 className="auth-title">{isSignup ? "Create your account" : "Welcome back"}</h1>
            <p className="auth-intro">
              {isSignup
                ? "Create an account to save paper portfolios and trade them forward."
                : "Log in to use paper trading. Backtesting needs no account."}
            </p>
          </div>

          <label className="auth-field">
            <span>Email</span>
            <input
              type="email"
              autoComplete="email"
              required
              value={email}
              disabled={loading}
              onChange={(e) => setEmail(e.target.value)}
            />
          </label>
          <label className="auth-field">
            <span>Password</span>
            <input
              type="password"
              autoComplete={isSignup ? "new-password" : "current-password"}
              required
              minLength={isSignup ? MIN_PASSWORD : undefined}
              value={password}
              disabled={loading}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>

          <button className="run-btn auth-submit" type="submit" disabled={loading || !authConfigured}>
            {loading && <Loader2 size={13} className="animate-spin" />}
            {isSignup ? "Create account" : "Log in"}
          </button>

          <div aria-live="polite">
            {!authConfigured ? (
              <div className="auth-message error">Login isn&apos;t set up: the Supabase settings are missing.</div>
            ) : error ? (
              <div className="auth-message error">{error}</div>
            ) : notice ? (
              <div className="auth-message">{notice}</div>
            ) : expired && !loading ? (
              <div className="auth-message error">Your session has expired. Please log in again.</div>
            ) : null}
          </div>
        </form>
      </div>
    </div>
  );
}
