/**
 * Local stand-in for the Worker. Defaults to dry-run so it never calls GitHub.
 * Production deploy must not set SUBMISSION_DRY_RUN.
 */
import http from 'node:http';
import { handleRequest } from './src/index.js';

const port = Number(process.env.PORT || 8787);
const env = {
  ALLOWED_ORIGINS: process.env.ALLOWED_ORIGINS
    || 'https://matsjekk.com,https://www.matsjekk.com,https://einars-apps.github.io',
  GITHUB_REPO: process.env.GITHUB_REPO || 'Einars-Apps/Matsjekk',
  GITHUB_TOKEN: process.env.GITHUB_TOKEN || '',
  MAX_SUBMISSIONS_PER_HOUR: process.env.MAX_SUBMISSIONS_PER_HOUR || '5',
  SUBMISSION_DRY_RUN: process.env.SUBMISSION_DRY_RUN || '1',
};

const server = http.createServer(async (req, res) => {
  const chunks = [];
  for await (const chunk of req) chunks.push(chunk);
  const body = Buffer.concat(chunks);
  const headers = new Headers();
  for (const [key, value] of Object.entries(req.headers)) {
    if (value == null) continue;
    headers.set(key, Array.isArray(value) ? value.join(',') : String(value));
  }
  const request = new Request(`http://127.0.0.1:${port}${req.url || '/'}`, {
    method: req.method,
    headers,
    body: req.method === 'GET' || req.method === 'HEAD' ? undefined : body,
  });
  const response = await handleRequest(request, env);
  const outHeaders = {};
  response.headers.forEach((value, key) => {
    outHeaders[key] = value;
  });
  res.writeHead(response.status, outHeaders);
  res.end(Buffer.from(await response.arrayBuffer()));
});

server.listen(port, '127.0.0.1', () => {
  console.log(`farmshop submission dev server http://127.0.0.1:${port} dry_run=${env.SUBMISSION_DRY_RUN}`);
});
