import importlib.util
from pathlib import Path

import pytest
import requests


def load_module():
    path = Path(__file__).resolve().parents[1] / 'norway_website_check.py'
    spec = importlib.util.spec_from_file_location('norway_website_check_under_test', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Response:
    def __init__(self, status, body=b'', url='https://shop.example/'):
        self.status_code = status
        self.url = url
        self._body_prefix = body

    def close(self):
        return None


def test_invalid_website_is_dead_without_a_request():
    module = load_module()

    def fetch(_url):
        raise AssertionError('invalid values are not requested')

    entry = module.check_website('Facebook: Solvang gård', fetch=fetch, attempts=2, sleep=lambda _seconds: None)
    assert entry['verdict'] == 'dead'
    assert entry['reason'] == 'ikke en gyldig nettadresse'

    spaced = module.check_website('https://Fuglestein fruktgard.', fetch=fetch, attempts=1, sleep=lambda _seconds: None)
    assert spaced['verdict'] == 'dead'


def test_http_404_is_dead_and_403_429_are_kept():
    module = load_module()

    missing = module.check_website(
        'https://shop.example/missing',
        fetch=lambda _url: Response(404, b'<title>Not found</title>'),
        attempts=2,
        sleep=lambda _seconds: None,
    )
    assert missing['verdict'] == 'dead'
    assert missing['reason'] == 'HTTP 404'

    blocked = module.check_website(
        'https://shop.example/',
        fetch=lambda _url: Response(403, b'forbidden'),
        attempts=2,
        sleep=lambda _seconds: None,
    )
    assert blocked['verdict'] == 'ok'
    assert blocked['reason'] == 'blokkert'

    limited = module.check_website(
        'https://shop.example/',
        fetch=lambda _url: Response(429, b'slow down'),
        attempts=1,
        sleep=lambda _seconds: None,
    )
    assert limited['verdict'] == 'ok'


def test_flaky_server_error_is_retried_and_a_later_success_is_kept():
    module = load_module()
    calls = {'count': 0}

    def fetch(_url):
        calls['count'] += 1
        if calls['count'] == 1:
            return Response(502, b'bad gateway')
        return Response(200, b'<html><title>Gardsbutikk</title><p>Apent</p></html>')

    entry = module.check_website('https://shop.example/', fetch=fetch, attempts=2, sleep=lambda _seconds: None)
    assert calls['count'] == 2
    assert entry['verdict'] == 'ok'


def test_timeout_is_dead_only_after_retry():
    module = load_module()
    calls = {'count': 0}

    def fetch(_url):
        calls['count'] += 1
        raise requests.Timeout('timed out')

    entry = module.check_website('https://shop.example/', fetch=fetch, attempts=2, sleep=lambda _seconds: None)
    assert calls['count'] == 2
    assert entry['verdict'] == 'dead'
    assert entry['reason'] == 'tidsavbrudd'


def test_parked_page_and_unrelated_redirect_are_dead():
    module = load_module()
    parked = module.check_website(
        'https://shop.example/',
        fetch=lambda _url: Response(200, b'<html><title>shop.example</title>This domain is for sale. Buy this domain.</html>'),
        attempts=1,
        sleep=lambda _seconds: None,
    )
    assert parked['verdict'] == 'dead'
    assert parked['reason'] == 'parkert eller til salgs'

    def redirect(_url):
        return Response(200, b'<html><title>HugeDomains</title><p>profile</p></html>', url='https://www.hugedomains.com/domain_profile.cfm?d=shop.example')

    moved = module.check_website('https://shop.example/', fetch=redirect, attempts=1, sleep=lambda _seconds: None)
    assert moved['verdict'] == 'dead'
    assert moved['reason'] == 'videresendt til parkert eller urelatert side'


def test_same_site_redirect_and_cloudflare_challenge_are_kept():
    module = load_module()

    def redirect(_url):
        return Response(200, b'<html><title>Garden</title><p>Velkommen</p></html>', url='https://www.shop.example/om')

    kept = module.check_website('https://shop.example/om', fetch=redirect, attempts=1, sleep=lambda _seconds: None)
    assert kept['verdict'] == 'ok'

    challenge = module.check_website(
        'https://shop.example/',
        fetch=lambda _url: Response(503, b'<title>Just a moment...</title>cf-browser-verification'),
        attempts=1,
        sleep=lambda _seconds: None,
    )
    assert challenge['verdict'] == 'ok'
    assert challenge['reason'] == 'blokkert'


def test_zero_budget_does_not_fetch_and_canary_failure_keeps_real_urls(monkeypatch):
    module = load_module()

    def fetch(_url):
        raise AssertionError('budget 0 must not fetch')

    cache = {'version': 1, 'results': {}}
    module.refresh_cache(['https://shop.example/'], cache=cache, seconds=0, fetch=fetch)
    assert cache['results'] == {}

    monkeypatch.setattr(module, '_canary_ok', lambda *_args, **_kwargs: False)
    monkeypatch.setattr(module, '_default_fetch', lambda _url: (_ for _ in ()).throw(AssertionError('scanned a host')))

    module.refresh_cache(
        ['https://shop.example/', 'Facebook: Solvang gård'],
        cache=cache,
        seconds=30,
        max_age_days=0,
    )
    assert module.cache_key('https://shop.example/') not in cache['results']
    invalid = cache['results']['Facebook: Solvang gård']
    assert invalid['verdict'] == 'dead'
    assert invalid['reason'] == 'ikke en gyldig nettadresse'


def test_bare_domain_is_requested_with_https_and_keeps_its_stored_key():
    module = load_module()
    seen = []

    def fetch(url):
        seen.append(url)
        return Response(200, b'<html><title>Sanden</title></html>', url='https://sandengard.no/')

    entry = module.check_website('www.sandengard.no', fetch=fetch, attempts=1, sleep=lambda _seconds: None)
    assert seen == ['https://www.sandengard.no']
    assert entry['verdict'] == 'ok'
    assert module.cache_key('www.sandengard.no') == 'www.sandengard.no'


def test_registrar_parking_redirect_is_dead():
    module = load_module()

    def fetch(_url):
        return Response(200, b'<html><title>Parkering</title></html>', url='https://www.webhuset.no/parkering')

    entry = module.check_website(
        'https://www.ringvoldfrukthage.no',
        fetch=fetch,
        attempts=1,
        sleep=lambda _seconds: None,
    )
    assert entry['verdict'] == 'dead'
    assert entry['reason'] == 'videresendt til parkert eller urelatert side'


def test_ipv6_only_host_is_not_cleared_when_this_network_has_no_ipv6(monkeypatch):
    module = load_module()

    def fetch(_url):
        raise requests.ConnectionError('[Errno 101] Network is unreachable')

    monkeypatch.setattr(
        module.socket,
        'getaddrinfo',
        lambda *_args, **_kwargs: [(module.socket.AF_INET6, 0, 0, '', ('2620::1', 0))],
    )
    entry = module.check_website(
        'https://www.nordresand.no/',
        fetch=fetch,
        attempts=2,
        sleep=lambda _seconds: None,
    )
    assert entry['verdict'] == 'ok'
    assert entry['reason'] == 'ikke avklart'


def test_clear_dead_websites_changes_only_the_website_field():
    module = load_module()
    shop = {
        'id': 'shop_1',
        'name': 'Død lenke',
        'municipality': 'Voss',
        'address': 'Vossvegen 1',
        'lat': 60.63,
        'lon': 6.42,
        'website': 'https://gone.example/',
        'products': ['Ost'],
    }
    alive = dict(shop, id='shop_2', name='Levende', website='https://alive.example/')
    cache = {
        'version': 1,
        'results': {
            module.cache_key(shop['website']): {'verdict': 'dead', 'reason': 'HTTP 410'},
            module.cache_key(alive['website']): {'verdict': 'ok', 'reason': 'ok'},
        },
    }
    updated = module.clear_dead_websites([shop, alive], cache)
    assert updated[0]['website'] is None
    assert updated[0]['name'] == 'Død lenke'
    assert updated[0]['address'] == 'Vossvegen 1'
    assert updated[0]['lat'] == 60.63
    assert updated[0]['products'] == ['Ost']
    assert updated[1]['website'] == 'https://alive.example/'
    assert shop['website'] == 'https://gone.example/'


def test_refresh_swallows_unexpected_checker_errors():
    module = load_module()

    def fetch(_url):
        raise RuntimeError('boom')

    cache = {'version': 1, 'results': {}}
    returned = module.refresh_cache(
        ['https://shop.example/'],
        cache=cache,
        seconds=5,
        max_age_days=0,
        fetch=fetch,
        workers=1,
    )
    assert returned is cache
    assert cache['results'] == {}


def test_facebook_share_link_keeps_403_400_and_bot_block():
    module = load_module()
    facebook = 'https://www.facebook.com/share/1QpzCFponn/'
    cases = [
        (403, b'forbidden', 'blokkert'),
        (400, b'bad request', 'HTTP 400'),
        (403, b'<html><title>Just a moment...</title>cf-browser-verification</html>', 'blokkert'),
        (200, b'<title>Just a moment...</title>enable javascript and cookies to continue', 'blokkert'),
    ]
    for status, body, reason in cases:
        entry = module.check_website(
            facebook,
            fetch=lambda _url, status=status, body=body: Response(status, body, url=facebook),
            attempts=2,
            sleep=lambda _seconds: None,
        )
        assert entry['verdict'] == 'ok'
        assert entry['reason'] == reason
        shop = {
            'name': 'Kàdn & Alde',
            'website': facebook,
            'address': 'Apalvegen 81, 5730 Ulvik',
            'municipality': 'Ulvik',
        }
        cache = {'version': 1, 'results': {module.cache_key(facebook): entry}}
        kept = module.clear_dead_websites([shop], cache)
        assert kept[0]['website'] == facebook
        assert kept[0]['address'] == shop['address']
        assert kept[0]['name'] == 'Kàdn & Alde'

    cache = {'version': 1, 'results': {}}
    module.refresh_cache(
        [facebook],
        cache=cache,
        seconds=5,
        max_age_days=0,
        fetch=lambda _url: Response(403, b'forbidden', url=facebook),
        workers=1,
    )
    stored = cache['results'][module.cache_key(facebook)]
    assert stored['verdict'] == 'ok'
    assert stored['reason'] == 'blokkert'
    kept = module.clear_dead_websites([{'website': facebook, 'name': 'Kàdn & Alde'}], cache)
    assert kept[0]['website'] == facebook
