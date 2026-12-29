const MESSAGES = {
  invalid_credentials: "Wrong email or password.",
  email_not_confirmed: "Confirm your email first: open the link we sent you, then log in.",
  user_already_exists: "That email is already registered. Log in instead.",
  email_exists: "That email is already registered. Log in instead.",
  email_address_invalid: "That email address can't be used. Try another one.",
  email_address_not_authorized: "We can't send a confirmation email to that address yet.",
  over_email_send_rate_limit: "Too many confirmation emails sent. Try again later.",
  over_request_rate_limit: "Too many attempts. Wait a few minutes and try again.",
  signup_disabled: "New sign-ups are currently closed.",
  user_banned: "This account has been suspended.",
};

/** A short, user-facing message for a Supabase Auth error. */
export function authErrorMessage(error) {
  if (error?.name === "AuthRetryableFetchError") {
    return "Could not reach the login service. Check your connection and try again.";
  }
  // Supabase's own text says which password rule failed.
  if (error?.code === "weak_password") return error.message;
  return MESSAGES[error?.code] || "Something went wrong. Please try again.";
}
