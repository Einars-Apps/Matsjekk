import assert from 'node:assert/strict';
import { afterEach, describe, it } from 'node:test';
import {
  handleRequest,
  resetRateLimitForTests,
  validateSubmission,
} from '../src/index.js';

const ORIGIN = 'https://matsjekk.com';
const originalFetch = globalThis.fetch;

function env(overrides = {}) {
  return {
    ALLOWED_ORIGINS: 'https://matsjekk.com,https://www.matsjekk.com,https://einars-apps.github.io',
    GITHUB_REPO: 'Einars-Apps/Matsjekk',
    GITHUB_TOKEN: 'test-token',
    MAX_SUBMISSIONS_PER_HOUR: '5',
    ...overrides,
  };
}

function post(body, headers = {}) {
  return new Request('https://matsjekk-farmshop-submission.example/', {
    method: 'POST',
    headers: {
      Origin: ORIGIN,
      'Content-Type': 'application/json',
      'CF-Connecting-IP': '203.0.113.10',
      ...headers,
    },
    body: JSON.stringify(body),
  });
}

function suggestion(overrides = {}) {
  return {
    kind: 'suggestion',
    name: 'Solheim gård',
    country: 'Norge',
    region: 'Akershus',
    municipality: 'Asker',
    address: 'Gårdsveien 1',
    website: 'https://solheim.example',
    products: 'egg og ost',
    email: 'besok@example.com',
    humanCheck: true,
    hp_field: '',
    page: 'gardsbutikker',
    ...overrides,
  };
}

afterEach(() => {
  resetRateLimitForTests();
  globalThis.fetch = originalFetch;
});

describe('validateSubmission', () => {
  it('accepts a suggestion with region and no municipality', () => {
    const result = validateSubmission(suggestion({ municipality: '' }));
    assert.equal(result.submission.region, 'Akershus');
    assert.equal(result.error, undefined);
  });

  it('rejects a report without a reason', () => {
    const result = validateSubmission({ kind: 'report', name: 'Butikken', reason: 'x', humanCheck: true });
    assert.equal(result.code, 'missing_fields');
  });
});

describe('handleRequest', () => {
  it('answers CORS preflight for the site and for localhost', async () => {
    const response = await handleRequest(new Request('https://example/', {
      method: 'OPTIONS',
      headers: { Origin: 'http://127.0.0.1:8000' },
    }), env());
    assert.equal(response.status, 204);
    assert.equal(response.headers.get('Access-Control-Allow-Origin'), 'http://127.0.0.1:8000');
  });

  it('rejects a foreign origin', async () => {
    const response = await handleRequest(post(suggestion(), { Origin: 'https://evil.example' }), env());
    assert.equal(response.status, 403);
    const body = await response.json();
    assert.equal(body.code, 'origin');
  });

  it('rejects GET', async () => {
    const response = await handleRequest(new Request('https://example/', { method: 'GET' }), env());
    assert.equal(response.status, 405);
  });

  it('swallows the honeypot without calling GitHub', async () => {
    let called = false;
    globalThis.fetch = async () => {
      called = true;
      throw new Error('should not call GitHub');
    };
    const response = await handleRequest(post(suggestion({ hp_field: 'https://spam.example' })), env());
    const body = await response.json();
    assert.equal(response.status, 200);
    assert.equal(body.ok, true);
    assert.equal(body.issue, 0);
    assert.equal(called, false);
  });

  it('requires the human check', async () => {
    const response = await handleRequest(post(suggestion({ humanCheck: false })), env());
    const body = await response.json();
    assert.equal(response.status, 400);
    assert.equal(body.code, 'human_check');
  });

  it('rejects an invalid email and a short shop name', async () => {
    const email = await handleRequest(post(suggestion({ email: 'ikke-en-epost' })), env());
    assert.equal((await email.json()).code, 'invalid_email');
    resetRateLimitForTests();
    const name = await handleRequest(post(suggestion({ name: '1' })), env());
    assert.equal((await name.json()).code, 'invalid_name');
  });

  it('creates a suggestion issue with submission and the public-form marker', async () => {
    let captured;
    globalThis.fetch = async (_url, init) => {
      captured = JSON.parse(init.body);
      assert.equal(init.headers.Authorization, 'Bearer test-token');
      return new Response(JSON.stringify({ number: 42 }), { status: 201 });
    };
    const response = await handleRequest(post(suggestion()), env());
    const body = await response.json();
    assert.equal(response.status, 201);
    assert.equal(body.issue, 42);
    assert.equal(captured.title, '[Suggestion] Solheim gård');
    assert.deepEqual(captured.labels, ['submission']);
    assert.equal(captured.labels.includes('create-data-pr'), false);
    assert.match(captured.body, /submitted_from: "public-form"/);
    assert.match(captured.body, /auto_process: "false"/);
    assert.match(captured.body, /shop_id: ""/);
    assert.match(captured.body, /contact_email: "besok@example.com"/);
    assert.match(captured.body, /products: "egg og ost"/);
    assert.doesNotMatch(captured.body, /test-token/);
  });

  it('creates a report issue with the shop id and the report label', async () => {
    let captured;
    globalThis.fetch = async (_url, init) => {
      captured = JSON.parse(init.body);
      return new Response(JSON.stringify({ number: 7 }), { status: 201 });
    };
    const response = await handleRequest(post({
      kind: 'report',
      name: 'Den Grøne Butikken',
      country: 'Norway',
      region: 'Vestland',
      municipality: 'Voss',
      address: 'Gate 2',
      website: 'dengrone.example',
      reason: 'Stengt for godt',
      email: '',
      shopId: '596354455',
      page: 'okologiske-gardsbutikker',
      humanCheck: true,
    }), env());
    const body = await response.json();
    assert.equal(response.status, 201);
    assert.equal(body.issue, 7);
    assert.equal(captured.title, '[Report] Den Grøne Butikken');
    assert.deepEqual(captured.labels, ['report']);
    assert.match(captured.body, /shop_id: "596354455"/);
    assert.match(captured.body, /page: "okologiske-gardsbutikker"/);
    assert.match(captured.body, /submitted_from: "public-form"/);
  });

  it('retries without labels when GitHub rejects the label', async () => {
    const labelsSeen = [];
    globalThis.fetch = async (_url, init) => {
      const payload = JSON.parse(init.body);
      labelsSeen.push(payload.labels);
      if (payload.labels.length) {
        return new Response(JSON.stringify({ message: 'Label does not exist' }), { status: 422 });
      }
      return new Response(JSON.stringify({ number: 9 }), { status: 201 });
    };
    const response = await handleRequest(post(suggestion()), env());
    assert.equal(response.status, 201);
    assert.deepEqual(labelsSeen, [['submission'], []]);
  });

  it('rate limits by IP', async () => {
    globalThis.fetch = async () => new Response(JSON.stringify({ number: 1 }), { status: 201 });
    const limited = env({ MAX_SUBMISSIONS_PER_HOUR: '2' });
    assert.equal((await handleRequest(post(suggestion()), limited)).status, 201);
    assert.equal((await handleRequest(post(suggestion()), limited)).status, 201);
    const blocked = await handleRequest(post(suggestion()), limited);
    assert.equal(blocked.status, 429);
    assert.equal((await blocked.json()).code, 'rate_limit');
  });

  it('returns 500 when the token secret is missing', async () => {
    const response = await handleRequest(post(suggestion()), env({ GITHUB_TOKEN: '' }));
    assert.equal(response.status, 500);
    assert.equal((await response.json()).code, 'server');
  });

  it('does not call GitHub in dry-run', async () => {
    let called = false;
    globalThis.fetch = async () => {
      called = true;
      throw new Error('should not call GitHub');
    };
    const response = await handleRequest(post(suggestion()), env({ SUBMISSION_DRY_RUN: '1', GITHUB_TOKEN: '' }));
    const body = await response.json();
    assert.equal(response.status, 201);
    assert.equal(body.dryRun, true);
    assert.equal(called, false);
  });

  it('returns 502 when GitHub fails', async () => {
    globalThis.fetch = async () => new Response('nope', { status: 500 });
    const response = await handleRequest(post(suggestion()), env());
    assert.equal(response.status, 502);
    assert.equal((await response.json()).code, 'upstream');
  });
});
