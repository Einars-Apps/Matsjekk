#!/usr/bin/env python3
"""Decide whether a Norwegian farm-shop website is safe to show as Nettside.

The nightly fetch copies website fields from Lokalmat, Hanen, OSM and seeds.
A confirmed-dead result is cached and applied again after every merge, so a
later fetch cannot put the same broken link back. 403, 429 and bot challenges
stay, because those responses do not mean the shop page is gone.

Network errors never abort the caller. A time budget stops the check early,
and URLs that were not checked keep the website they already had.
"""
import json
import re
import socket
import threading
import time
import warnings
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, urlunparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

CACHE_PATH = Path(__file__).resolve().parent / 'data' / 'norway_website_checks.json'
CACHE_VERSION = 1
CONNECT_TIMEOUT_SECONDS = 5
READ_TIMEOUT_SECONDS = 10
DEFAULT_ATTEMPTS = 2
MAX_BODY_BYTES = 48_000
CANARY_URL = 'https://example.com/'

USER_AGENT = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
    '(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36'
)

# Final registrable domains that mean the shop domain itself is parked or for sale.
_PARKING_DOMAINS = {
    'sedo.com', 'sedoparking.com', 'hugedomains.com', 'dan.com', 'afternic.com',
    'undeveloped.com', 'parkingcrew.net', 'bodis.com', 'above.com', 'domainmarket.com',
    'uniregistry.com', 'aftermarket.pl', 'namebright.com', 'sav.com', 'atom.com',
    'parklogic.com', 'dnparking.com', 'cashparking.com', 'skenzo.com',
    'domainsponsor.com', 'fabulous.com', 'secureserver.net',
}
# Registrar homepages. Landing here from a different domain means the shop site is gone.
_REGISTRAR_DOMAINS = {
    'one.com', 'domeneshop.no', 'domainnameshop.com', 'simply.com', 'loopia.com',
    'loopia.se', 'webhuset.no', 'proisp.no', 'uniweb.no', 'misshosting.com',
    'hostinger.com', 'namecheap.com',
}
_MULTI_PART_SUFFIXES = {
    'co.uk', 'org.uk', 'ac.uk', 'gov.uk',
    'com.au', 'net.au', 'org.au',
    'co.nz', 'org.nz',
    'co.jp', 'ne.jp',
    'com.br', 'com.tr',
}
_SHORT_PATHS = {'', '/', '/en', '/no', '/nb', '/nn', '/sv', '/da', '/de'}
_BOT_MARKERS = (
    'cf-browser-verification',
    'cf-challenge',
    '/cdn-cgi/challenge',
    'just a moment...',
    'attention required! | cloudflare',
    'checking your browser before accessing',
    'enable javascript and cookies to continue',
    'datadome',
    'pardon our interruption',
    'aws waf',
)
_PARKED_TEXT = re.compile(
    r'domain(?: name)? is (?:for sale|parked)'
    r'|this domain (?:is|may be) for sale'
    r'|buy this domain'
    r'|this (?:web ?page|site) is parked'
    r'|courtesy of godaddy'
    r'|godaddy\.com/forsale'
    r'|sedoparking'
    r'|hugedomains\.com'
    r'|dette domenet er til salgs'
    r'|domenet er til salgs'
    r'|domenet er parkert'
    r'|denne (?:nettsiden|siden) er parkert'
    r'|this account has been suspended'
    r'|account (?:has been )?suspended'
    r'|this (?:site|website) (?:is|has been) suspended'
    r'|domain has expired'
    r'|this domain (?:has )?expired'
    r'|website expired'
    r'|nettstedet er ikke i bruk'
    r'|webhotellet er stengt'
    r'|kontoen er (?:suspendert|stengt)',
    re.IGNORECASE,
)
_SOFT_404_TITLE = re.compile(
    r'\b(404|page not found|siden finnes ikke|siden ble ikke funnet|not found)\b',
    re.IGNORECASE,
)
_TITLE = re.compile(r'<title[^>]*>(.*?)</title>', re.IGNORECASE | re.DOTALL)
_META_REFRESH = re.compile(
    r'http-equiv=["\']refresh["\'][^>]*content=["\'][^"\']*url=([^"\'>\s]+)',
    re.IGNORECASE,
)

_thread_state = threading.local()


class _Flaky(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def prepare_url(value):
    """Return a requestable http(s) URL, or None when the stored value is not one."""
    raw = (value or '').strip()
    if not raw or any(char.isspace() for char in raw):
        return None
    if '://' not in raw:
        return None
    try:
        parsed = urlparse(raw)
    except ValueError:
        return None
    if parsed.scheme not in {'http', 'https'}:
        return None
    host = parsed.hostname
    if not host or '.' not in host or any(char.isspace() for char in host):
        return None
    return raw


def request_url(value):
    """URL to fetch. A bare domain is requested with https, and the stored value is left as it is."""
    prepared = prepare_url(value)
    if prepared:
        return prepared
    raw = (value or '').strip()
    if not raw or any(char.isspace() for char in raw) or '://' in raw:
        return None
    if '/' in raw.split('?', 1)[0]:
        return None
    candidate = prepare_url('https://' + raw)
    return candidate


def cache_key(value):
    """Stable key for one stored website. Invalid values keep their own key."""
    raw = (value or '').strip()
    if not raw:
        return ''
    prepared = prepare_url(raw)
    if not prepared:
        return raw
    parsed = urlparse(prepared)
    host = (parsed.hostname or '').lower().rstrip('.')
    try:
        host = host.encode('idna').decode('ascii')
    except UnicodeError:
        pass
    port = parsed.port
    default_port = (parsed.scheme == 'http' and port == 80) or (parsed.scheme == 'https' and port == 443)
    netloc = host if not port or default_port else f'{host}:{port}'
    path = parsed.path or ''
    if len(path) > 1 and path.endswith('/'):
        path = path[:-1]
    return urlunparse((parsed.scheme.lower(), netloc, path, '', parsed.query, ''))


def load_cache(path=None):
    cache_path = Path(path) if path else CACHE_PATH
    try:
        payload = json.loads(cache_path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return {'version': CACHE_VERSION, 'results': {}}
    results = payload.get('results') if isinstance(payload, dict) else None
    if not isinstance(results, dict):
        return {'version': CACHE_VERSION, 'results': {}}
    return {'version': CACHE_VERSION, 'results': results}


def save_cache(cache, path=None):
    cache_path = Path(path) if path else CACHE_PATH
    results = cache.get('results') or {}
    payload = {
        'version': CACHE_VERSION,
        'results': {key: results[key] for key in sorted(results)},
    }
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = cache_path.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temporary.replace(cache_path)


def _registrable_domain(host):
    host = (host or '').lower().rstrip('.')
    if host.startswith('www.'):
        host = host[4:]
    try:
        host = host.encode('idna').decode('ascii')
    except UnicodeError:
        pass
    labels = [label for label in host.split('.') if label]
    if len(labels) < 2:
        return host
    tail = '.'.join(labels[-2:])
    if tail in _MULTI_PART_SUFFIXES and len(labels) >= 3:
        return '.'.join(labels[-3:])
    return tail


def _host_of(url):
    try:
        return urlparse(url).hostname or ''
    except ValueError:
        return ''


def _body_text(response):
    raw = getattr(response, '_body_prefix', b'') or b''
    if isinstance(raw, str):
        return raw[:MAX_BODY_BYTES]
    return raw[:MAX_BODY_BYTES].decode('utf-8', errors='replace')


def _title_of(body):
    match = _TITLE.search(body or '')
    if not match:
        return ''
    title = re.sub(r'\s+', ' ', match.group(1)).strip()
    return title[:180]


def _is_bot_block(status, body):
    if status not in {200, 401, 403, 429, 503} and not 500 <= status <= 599:
        return False
    lowered = (body or '').lower()
    return any(marker in lowered for marker in _BOT_MARKERS)


def _is_suspended_path(url):
    path = (urlparse(url).path or '').lower()
    return 'suspendedpage' in path or 'account_suspended' in path or path.rstrip('/') in {'/404', '/not-found', '/notfound'}


def _parking_reason(original_url, final_url, body):
    final_host = _registrable_domain(_host_of(final_url))
    original_host = _registrable_domain(_host_of(original_url))
    moved = bool(final_host) and final_host != original_host
    path = urlparse(final_url).path or ''
    text = body or ''
    parked_text = bool(_PARKED_TEXT.search(text))
    refresh = _META_REFRESH.search(text)
    refresh_parked = False
    if refresh:
        target = refresh.group(1)
        refresh_host = _registrable_domain(_host_of(target))
        refresh_parked = refresh_host in _PARKING_DOMAINS or refresh_host in _REGISTRAR_DOMAINS
    godaddy_sale = final_host == 'godaddy.com' and ('forsale' in path.lower() or 'forsale' in (final_url or '').lower())
    parked_domain = final_host in _PARKING_DOMAINS or godaddy_sale or refresh_parked
    short_path = path.rstrip('/') in {item.rstrip('/') for item in _SHORT_PATHS} or path in _SHORT_PATHS
    registrar_parking_path = 'park' in path.lower()
    registrar_home = moved and final_host in _REGISTRAR_DOMAINS and (short_path or registrar_parking_path)
    if not (parked_text or parked_domain or registrar_home):
        return None
    if moved or refresh_parked or registrar_home:
        return 'videresendt til parkert eller urelatert side'
    return 'parkert eller til salgs'


def classify_response(original_url, response):
    """Return verdict, reason, retryable for one completed HTTP response."""
    status = int(getattr(response, 'status_code', 0) or 0)
    final_url = getattr(response, 'url', None) or original_url
    body = _body_text(response)
    if _is_bot_block(status, body) or status in {401, 403, 429}:
        return 'ok', 'blokkert', False, final_url
    if status == 404:
        return 'dead', 'HTTP 404', False, final_url
    if status == 410:
        return 'dead', 'HTTP 410', False, final_url
    if _is_suspended_path(final_url):
        return 'dead', 'siden finnes ikke', False, final_url
    parking = _parking_reason(original_url, final_url, body)
    if parking and 200 <= status < 500:
        return 'dead', parking, False, final_url
    if status == 200:
        title = _title_of(body)
        if title and len(title) < 90 and _SOFT_404_TITLE.search(title):
            return 'dead', 'siden finnes ikke', False, final_url
    if 500 <= status <= 599:
        return 'dead', f'HTTP {status}', True, final_url
    if 200 <= status < 400:
        return 'ok', 'ok', False, final_url
    # Other 4xx responses are often client or filter quirks, not a missing shop.
    return 'ok', f'HTTP {status}', False, final_url


def _session():
    session = getattr(_thread_state, 'session', None)
    if session is not None:
        return session
    session = requests.Session()
    retry = Retry(total=0, connect=0, read=0, redirect=0, status=0, other=0)
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('https://', adapter)
    session.mount('http://', adapter)
    _thread_state.session = session
    return session


def _read_limited(response):
    chunks = []
    size = 0
    try:
        for chunk in response.iter_content(chunk_size=4096):
            if not chunk:
                continue
            chunks.append(chunk)
            size += len(chunk)
            if size >= MAX_BODY_BYTES:
                break
    finally:
        response.close()
    response._body_prefix = b''.join(chunks)[:MAX_BODY_BYTES]
    return response


def _default_fetch(url):
    headers = {
        'User-Agent': USER_AGENT,
        'Accept': 'text/html,application/xhtml+xml;q=0.9,*/*;q=0.8',
    }
    try:
        response = _session().get(
            url,
            timeout=(CONNECT_TIMEOUT_SECONDS, READ_TIMEOUT_SECONDS),
            allow_redirects=True,
            stream=True,
            headers=headers,
        )
    except requests.exceptions.SSLError as error:
        # A hostname mismatch is often the host's parking certificate. Read the
        # page anyway so a Webhuset/registrar parking redirect is not mistaken
        # for a network failure. A normal page behind a bad certificate stays.
        if 'CERTIFICATE_VERIFY_FAILED' not in str(error):
            raise
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', category=Warning)
            response = _session().get(
                url,
                timeout=(CONNECT_TIMEOUT_SECONDS, READ_TIMEOUT_SECONDS),
                allow_redirects=True,
                stream=True,
                headers=headers,
                verify=False,
            )
    return _read_limited(response)


def _reason_for_request_error(error):
    text = f'{type(error).__name__}: {error}'.lower()
    if isinstance(error, requests.Timeout) or 'timed out' in text or 'timeout' in text:
        return 'tidsavbrudd'
    if (
        'nameresolution' in text
        or 'name or service not known' in text
        or 'nodename nor servname' in text
        or 'temporary failure in name resolution' in text
        or 'name resolution' in text
        or 'errno -2' in text
        or 'errno -5' in text and 'no address' in text
    ):
        return 'DNS-feil'
    return 'tilkoblingsfeil'


def _ipv6_only_unreachable(url, error):
    """True when the host has no IPv4 address and this network cannot route IPv6."""
    text = str(error).lower()
    if 'network is unreachable' not in text and 'errno 101' not in text:
        return False
    try:
        host = urlparse(url).hostname or ''
    except ValueError:
        return False
    if not host:
        return False
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return False
    families = {item[0] for item in infos}
    return bool(families) and socket.AF_INET not in families


def check_website(url, fetch=None, attempts=DEFAULT_ATTEMPTS, sleep=None):
    """Classify one website. Flaky failures are retried before a dead verdict."""
    fetch = fetch or _default_fetch
    pause = time.sleep if sleep is None else sleep
    key = cache_key(url)
    prepared = request_url(url)
    if not prepared:
        return _entry('dead', 'ikke en gyldig nettadresse', key or (url or '').strip())

    soft = None
    hard = None
    for attempt in range(max(1, attempts)):
        try:
            response = fetch(prepared)
            verdict, reason, retryable, final_url = classify_response(prepared, response)
        except requests.RequestException as error:
            if _ipv6_only_unreachable(prepared, error):
                return _entry('ok', 'ikke avklart', prepared)
            soft = _entry('dead', _reason_for_request_error(error), prepared)
            if attempt + 1 < attempts:
                pause(0.4)
                continue
            break
        entry = _entry(verdict, reason, final_url or prepared)
        if verdict == 'ok':
            return entry
        if not retryable:
            return entry
        hard = entry
        if attempt + 1 < attempts:
            pause(0.4)
            continue
    if hard:
        return hard
    return soft or _entry('dead', 'tilkoblingsfeil', prepared)


def _entry(verdict, reason, final_url):
    return {
        'verdict': verdict,
        'reason': reason,
        'final_url': (final_url or '')[:300],
        'checked_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
    }


def _needs_check(entry, max_age_days):
    if entry is None:
        return True
    if max_age_days is None:
        return False
    if max_age_days <= 0:
        return True
    checked = entry.get('checked_at') or ''
    try:
        moment = datetime.strptime(checked, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
    except ValueError:
        return True
    age_days = (datetime.now(timezone.utc) - moment).total_seconds() / 86400
    return age_days >= max_age_days


def urls_to_check(urls, cache, max_age_days=None):
    """Pick URLs the budget should spend. None means only URLs missing from the cache."""
    results = cache.get('results') or {}
    chosen = []
    seen = set()
    for url in urls:
        raw = (url or '').strip()
        if not raw:
            continue
        key = cache_key(raw)
        if not key or key in seen:
            continue
        seen.add(key)
        if _needs_check(results.get(key), max_age_days):
            chosen.append(raw)
    return chosen


def _canary_ok(fetch, attempts):
    try:
        entry = check_website(CANARY_URL, fetch=fetch, attempts=attempts, sleep=lambda _seconds: None)
    except Exception:
        return False
    return entry.get('verdict') == 'ok'


def refresh_cache(urls, cache=None, seconds=0, max_age_days=None, workers=12, fetch=None, attempts=DEFAULT_ATTEMPTS):
    """Check URLs within seconds. Returns the cache. Never raises.

    Connection, DNS and timeout verdicts are recorded only when a canary URL
    still answers. Otherwise a dead network would clear every shop.
    """
    cache = cache if cache is not None else {'version': CACHE_VERSION, 'results': {}}
    results = cache.setdefault('results', {})
    if seconds <= 0:
        return cache
    pending = urls_to_check(urls, cache, max_age_days=max_age_days)
    if not pending:
        return cache

    started = time.monotonic()
    deadline = started + seconds
    network_dead_ok = True
    if fetch is None:
        network_dead_ok = _canary_ok(fetch, attempts)
        if not network_dead_ok:
            # The checker itself cannot reach the internet. Record only values
            # that are not URLs. Leave every real website untouched.
            for url in pending:
                if prepare_url(url):
                    continue
                results[cache_key(url)] = check_website(url, fetch=fetch, attempts=1, sleep=lambda _seconds: None)
            return cache
        if time.monotonic() >= deadline:
            return cache

    def _run(url):
        return url, check_website(url, fetch=fetch, attempts=attempts, sleep=lambda _seconds: None)

    pool = ThreadPoolExecutor(max_workers=max(1, workers))
    futures = []
    try:
        futures = [pool.submit(_run, url) for url in pending]
        try:
            for future in as_completed(futures, timeout=max(0.1, deadline - time.monotonic())):
                try:
                    url, entry = future.result()
                except Exception:
                    continue
                if entry.get('verdict') == 'dead' and entry.get('reason') in {'DNS-feil', 'tilkoblingsfeil', 'tidsavbrudd'} and not network_dead_ok:
                    continue
                results[cache_key(url)] = entry
        except FuturesTimeoutError:
            pass
    except Exception:
        return cache
    finally:
        for future in futures:
            future.cancel()
        pool.shutdown(wait=False, cancel_futures=True)
    return cache


def clear_dead_websites(items, cache):
    """Set website to None where the cache has a dead verdict. Other fields stay."""
    results = (cache or {}).get('results') or {}
    cleared = []
    for item in items:
        website = (item.get('website') or '').strip()
        entry = results.get(cache_key(website)) if website else None
        if entry and entry.get('verdict') == 'dead':
            updated = dict(item)
            updated['website'] = None
            cleared.append(updated)
            continue
        cleared.append(item)
    return cleared


def dead_shop_rows(items, cache):
    """Shops whose current website the cache marks dead. Does not modify items."""
    results = (cache or {}).get('results') or {}
    rows = []
    for item in items:
        website = (item.get('website') or '').strip()
        if not website:
            continue
        entry = results.get(cache_key(website))
        if not entry or entry.get('verdict') != 'dead':
            continue
        rows.append({
            'id': item.get('id'),
            'name': item.get('name'),
            'municipality': item.get('municipality'),
            'website': website,
            'reason': entry.get('reason') or '',
            'final_url': entry.get('final_url') or '',
        })
    return rows
