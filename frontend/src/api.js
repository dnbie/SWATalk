export async function api(path, { method = 'GET', body } = {}) {
  const result = await fetch('/api' + path, {
    method,
    headers: body === undefined ? {} : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(18000),
  });
  if (!result.ok) {
    const data = await result.json().catch(() => ({}));
    const error = new Error(typeof data.detail === 'string' ? data.detail : 'The server could not process this request.');
    error.status = result.status;
    throw error;
  }
  return result.json();
}
