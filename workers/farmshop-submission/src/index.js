/**
 * Public farm-shop suggestion and error-report proxy.
 *
 * Same shape as the deployed news worker `matsjekk-news-submission`:
 * browser POST → validate → GitHub issue in Einars-Apps/Matsjekk.
 * The token is the Worker secret GITHUB_TOKEN. Never put it in the repo.
 *
 * News uses a `website` honeypot and a `humanCheck` checkbox (not Turnstile).
 * Farm shops need a real website field, so the honeypot here is `hp_field`.
 */

const BUCKET_WINDOW_MS = 60 * 60 * 1000;
const MAX_BODY_CHARS = 20000;
const rateBuckets = new Map();

const PAGES = new Set(['gardsbutikker', 'okologiske-gardsbutikker']);

export function resetRateLimitForTests() {
  rateBuckets.clear();
}

export function checkRateLimit(ip, maxPerHour) {
  const now = Date.now();
  let bucket = rateBuckets.get(ip);
  if (!bucket || now - bucket.start > BUCKET_WINDOW_MS) {
    bucket = { start: now, count: 0 };
    rateBuckets.set(ip, bucket);
  }
  bucket.count += 1;
  if (rateBuckets.size > 5000) {
    for (const [key, value] of rateBuckets) {
      if (now - value.start > BUCKET_WINDOW_MS) rateBuckets.delete(key);
    }
  }
  return bucket.count <= maxPerHour;
}

function allowedOriginList(allowedOrigins) {
  return String(allowedOrigins || '')
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean);
}

export function resolveCorsOrigin(origin, allowedOrigins) {
  const allowed = allowedOriginList(allowedOrigins);
  const fallback = allowed[0] || 'https://matsjekk.com';
  if (!origin) return fallback;
  if (allowed.includes(origin)) return origin;
  if (/^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(origin)) return origin;
  return '';
}

function corsHeaders(origin, allowedOrigins) {
  const allow = resolveCorsOrigin(origin, allowedOrigins);
  return {
    'Access-Control-Allow-Origin': allow || (allowedOriginList(allowedOrigins)[0] || 'https://matsjekk.com'),
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
    'Access-Control-Max-Age': '86400',
    Vary: 'Origin',
  };
}

function jsonResponse(body, status, origin, allowedOrigins) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      ...corsHeaders(origin, allowedOrigins),
    },
  });
}

export function sanitize(value, maxLen = 500) {
  if (typeof value !== 'string') return '';
  return value.replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, '').trim().slice(0, maxLen);
}

function yamlQuote(value) {
  const text = sanitize(value, 2000).replace(/\\/g, '\\\\').replace(/"/g, '\\"').replace(/\r?\n/g, ' ');
  return `"${text}"`;
}

function isHuman(value) {
  return value === true || value === 'true' || value === 'on' || value === '1' || value === 1;
}

function isPlausibleEmail(value) {
  if (!value) return true;
  if (value.length > 200) return false;
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
}

function isPlausibleWebsite(value) {
  if (!value) return true;
  if (/\s/.test(value)) return false;
  if (/^(javascript|data|file):/i.test(value)) return false;
  if (/^https?:\/\/[^\s]+$/i.test(value)) return true;
  return /^[a-z0-9.-]+\.[a-z]{2,}([/?#].*)?$/i.test(value);
}

function isPlausibleShopId(value) {
  if (!value) return true;
  return /^[A-Za-z0-9_.:-]{1,80}$/.test(value);
}

function nameIsUsable(name) {
  if (name.length < 2 || name.length > 120) return false;
  if (/^[\d\s\W]+$/.test(name)) return false;
  if (/https?:\/\//i.test(name)) return false;
  return true;
}

export function validateSubmission(data) {
  const kind = data.kind === 'report' ? 'report' : (data.kind === 'suggestion' ? 'suggestion' : '');
  if (!kind) return { error: 'Ugyldig skjematype.', code: 'invalid_kind' };

  const submission = {
    kind,
    name: sanitize(data.name, 120),
    country: sanitize(data.country, 80),
    region: sanitize(data.region, 120),
    municipality: sanitize(data.municipality, 120),
    address: sanitize(data.address, 300),
    website: sanitize(data.website, 300),
    products: sanitize(data.products, 800),
    reason: sanitize(data.reason, 2000),
    email: sanitize(data.email, 200),
    shopId: sanitize(data.shopId, 80),
    page: PAGES.has(data.page) ? data.page : 'gardsbutikker',
  };

  if (!nameIsUsable(submission.name)) {
    return { error: 'Skriv inn et skikkelig butikknavn.', code: 'invalid_name' };
  }
  if (!isPlausibleEmail(submission.email)) {
    return { error: 'E-postadressen ser ugyldig ut.', code: 'invalid_email' };
  }
  if (!isPlausibleWebsite(submission.website)) {
    return { error: 'Nettsiden må være en vanlig adresse, eller stå tom.', code: 'invalid_website' };
  }
  if (!isPlausibleShopId(submission.shopId)) {
    return { error: 'Oppføring-id ser ugyldig ut.', code: 'invalid_shop_id' };
  }

  if (kind === 'suggestion') {
    if (!submission.country) {
      return { error: 'Land må fylles ut.', code: 'missing_fields' };
    }
    if (!submission.municipality && !submission.region) {
      return { error: 'Fyll inn kommune eller region.', code: 'missing_fields' };
    }
  } else if (submission.reason.length < 3) {
    return { error: 'Beskriv hva som er feil.', code: 'missing_fields' };
  }

  return { submission };
}

function issueBody(submission) {
  return [
    '```yaml',
    `kind: ${yamlQuote(submission.kind)}`,
    `name: ${yamlQuote(submission.name)}`,
    `country: ${yamlQuote(submission.country)}`,
    `region: ${yamlQuote(submission.region)}`,
    `municipality: ${yamlQuote(submission.municipality)}`,
    `address: ${yamlQuote(submission.address)}`,
    `website: ${yamlQuote(submission.website)}`,
    `products: ${yamlQuote(submission.products)}`,
    `reason: ${yamlQuote(submission.reason)}`,
    `contact_email: ${yamlQuote(submission.email)}`,
    `shop_id: ${yamlQuote(submission.shopId)}`,
    `page: ${yamlQuote(submission.page)}`,
    'submitted_from: "public-form"',
    'auto_process: "false"',
    'notes: "Public form on matsjekk.com. Do not auto-commit to main."',
    '```',
    '',
    'Sendt fra det offentlige skjemaet på matsjekk.com.',
    'Dette skal gjennomgås manuelt. Ikke legg det inn i main automatisk.',
    submission.kind === 'report' && submission.shopId
      ? `Eksisterende oppføring: \`${submission.shopId}\`.`
      : '',
  ].filter(Boolean).join('\n');
}

async function createGithubIssue(env, title, body, labels) {
  const repo = env.GITHUB_REPO || 'Einars-Apps/Matsjekk';
  const token = env.GITHUB_TOKEN;
  const post = (issueLabels) => fetch(`https://api.github.com/repos/${repo}/issues`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: 'application/vnd.github+json',
      'Content-Type': 'application/json',
      'User-Agent': 'matsjekk-farmshop-worker/1.0',
      'X-GitHub-Api-Version': '2022-11-28',
    },
    body: JSON.stringify({
      title,
      body,
      labels: issueLabels,
    }),
  });

  let response = await post(labels);
  if (response.status === 422) {
    const errText = await response.text();
    if (/label/i.test(errText)) {
      response = await post([]);
    } else {
      return { ok: false, status: 422 };
    }
  }
  if (!response.ok) {
    console.error('GitHub API error', response.status);
    return { ok: false, status: response.status };
  }
  const issue = await response.json();
  return { ok: true, number: issue.number };
}

export async function handleRequest(request, env) {
  const origin = request.headers.get('Origin') || '';
  const allowedOrigins = env.ALLOWED_ORIGINS || 'https://matsjekk.com,https://www.matsjekk.com,https://einars-apps.github.io';

  if (request.method === 'OPTIONS') {
    return new Response(null, { status: 204, headers: corsHeaders(origin, allowedOrigins) });
  }

  if (request.method !== 'POST') {
    return jsonResponse({ error: 'Method not allowed', code: 'method' }, 405, origin, allowedOrigins);
  }

  if (origin && !resolveCorsOrigin(origin, allowedOrigins)) {
    return jsonResponse({ error: 'Origin ikke tillatt.', code: 'origin' }, 403, origin, allowedOrigins);
  }

  const ip = request.headers.get('CF-Connecting-IP') || 'unknown';
  const maxPerHour = Number.parseInt(env.MAX_SUBMISSIONS_PER_HOUR || '5', 10);
  const limit = Number.isFinite(maxPerHour) && maxPerHour > 0 ? maxPerHour : 5;
  if (!checkRateLimit(ip, limit)) {
    return jsonResponse(
      { error: 'For mange innsendinger. Prøv igjen om en stund.', code: 'rate_limit' },
      429,
      origin,
      allowedOrigins,
    );
  }

  let raw = '';
  try {
    raw = await request.text();
  } catch {
    return jsonResponse({ error: 'Ugyldig JSON', code: 'invalid_json' }, 400, origin, allowedOrigins);
  }
  if (raw.length > MAX_BODY_CHARS) {
    return jsonResponse({ error: 'Skjemaet er for stort.', code: 'too_large' }, 400, origin, allowedOrigins);
  }

  let data;
  try {
    data = JSON.parse(raw);
  } catch {
    return jsonResponse({ error: 'Ugyldig JSON', code: 'invalid_json' }, 400, origin, allowedOrigins);
  }
  if (!data || typeof data !== 'object' || Array.isArray(data)) {
    return jsonResponse({ error: 'Ugyldig JSON', code: 'invalid_json' }, 400, origin, allowedOrigins);
  }

  // Honeypot. News uses `website`; that field is real here.
  if (sanitize(data.hp_field, 500)) {
    return jsonResponse({ ok: true, issue: 0 }, 200, origin, allowedOrigins);
  }

  if (!isHuman(data.humanCheck)) {
    return jsonResponse(
      { error: 'Bekreft at du ikke er en robot.', code: 'human_check' },
      400,
      origin,
      allowedOrigins,
    );
  }

  const validated = validateSubmission(data);
  if (validated.error) {
    return jsonResponse(validated, 400, origin, allowedOrigins);
  }

  const submission = validated.submission;
  const titlePrefix = submission.kind === 'report' ? '[Report]' : '[Suggestion]';
  const labels = submission.kind === 'report' ? ['report'] : ['submission'];
  const body = issueBody(submission);

  if (String(env.SUBMISSION_DRY_RUN || '') === '1') {
    return jsonResponse({ ok: true, issue: null, dryRun: true }, 201, origin, allowedOrigins);
  }

  if (!env.GITHUB_TOKEN) {
    console.error('GITHUB_TOKEN is not configured');
    return jsonResponse({ error: 'Server configuration error', code: 'server' }, 500, origin, allowedOrigins);
  }

  try {
    const created = await createGithubIssue(env, `${titlePrefix} ${submission.name}`, body, labels);
    if (!created.ok) {
      return jsonResponse(
        { error: 'Kunne ikke opprette moderasjonssak. Prøv igjen senere.', code: 'upstream' },
        502,
        origin,
        allowedOrigins,
      );
    }
    return jsonResponse({ ok: true, issue: created.number }, 201, origin, allowedOrigins);
  } catch (error) {
    console.error('GitHub API request failed', error && error.name);
    return jsonResponse(
      { error: 'Nettverksfeil ved kontakt med GitHub.', code: 'upstream' },
      502,
      origin,
      allowedOrigins,
    );
  }
}

export default {
  fetch(request, env) {
    return handleRequest(request, env);
  },
};
