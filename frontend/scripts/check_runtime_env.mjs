const value = process.env.NEXT_PUBLIC_API_URL;
try {
  const url = new URL(value ?? '');
  if (url.protocol !== 'https:' || ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)
      || url.username || url.password || url.pathname !== '/' || url.search || url.hash) throw new Error();
} catch {
  throw new Error('Configure NEXT_PUBLIC_API_URL with the HTTPS origin of the deployed backend.');
}
