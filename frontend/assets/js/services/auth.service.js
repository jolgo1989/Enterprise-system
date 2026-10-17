const SIMULATED_DELAY_MS = 600;

function wait(milliseconds) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

// Stage 3 placeholder: no real authentication happens here yet.
// In stages 5 and 6 this function will call Supabase Auth.
export async function loginUser(credentials) {
  void credentials;
  await wait(SIMULATED_DELAY_MS);
  return { status: "not_connected" };
}

// Stage 3 placeholder: no real registration happens here yet.
export async function registerUser(data) {
  void data;
  await wait(SIMULATED_DELAY_MS);
  return { status: "not_connected" };
}
