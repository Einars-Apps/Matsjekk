import importlib.util
from pathlib import Path

import pytest
import requests


def load_module():
    path = Path(__file__).resolve().parents[1] / 'fetch_farmshops.py'
    spec = importlib.util.spec_from_file_location('fetch_farmshops_under_test', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module._reset_fetch_runtime_state()
    return module


def test_rate_limit_skips_endpoint_instead_of_retrying_it(monkeypatch):
    module = load_module()
    calls = []

    def post(endpoint, query):
        calls.append(endpoint)
        if endpoint == module.OVERPASS_ENDPOINTS[0]:
            raise module.OverpassUnavailable('429 from first', module.RATE_LIMIT_COOLDOWN_SECONDS)
        return [{
            'id': 1,
            'lat': 60.0,
            'lon': 10.0,
            'tags': {'name': 'Gårdsbutikk'},
        }]

    monkeypatch.setattr(module, '_post_overpass', post)
    monkeypatch.setattr(module.time, 'sleep', lambda *_args, **_kwargs: None)

    items = module._fetch_overpass_filtered('[out:json];', 'NO')

    assert items[0]['name'] == 'Gårdsbutikk'
    assert calls == module.OVERPASS_ENDPOINTS[:2]
    assert module._endpoint_available(module.OVERPASS_ENDPOINTS[0]) is False


def test_unreachable_endpoint_is_not_called_again(monkeypatch):
    module = load_module()
    calls = []

    def post(endpoint, query):
        calls.append(endpoint)
        raise module.OverpassUnavailable(
            'network unreachable',
            module.CONNECT_FAILURE_COOLDOWN_SECONDS,
        )

    monkeypatch.setattr(module, '_post_overpass', post)
    monkeypatch.setattr(module.time, 'sleep', lambda *_args, **_kwargs: None)

    with pytest.raises(RuntimeError, match='All endpoints failed'):
        module._fetch_overpass_filtered('[out:json];', 'ES')

    assert calls == list(module.OVERPASS_ENDPOINTS)


def test_connection_error_fails_fast_with_cooldown(monkeypatch):
    module = load_module()
    captured = {}

    def boom(*_args, **kwargs):
        captured['timeout'] = kwargs.get('timeout')
        raise requests.ConnectionError('Network is unreachable')

    monkeypatch.setattr(module.SESSION, 'post', boom)

    with pytest.raises(module.OverpassUnavailable) as exc:
        module._post_overpass('https://lz4.overpass-api.de/api/interpreter', 'q')

    assert captured['timeout'] == (
        module.CONNECT_TIMEOUT_SECONDS,
        module.READ_TIMEOUT_SECONDS,
    )
    assert exc.value.cooldown_seconds == module.CONNECT_FAILURE_COOLDOWN_SECONDS


def test_http_429_uses_retry_after_as_minimum_cooldown(monkeypatch):
    module = load_module()

    class Response:
        status_code = 429
        headers = {'Retry-After': '30'}

    monkeypatch.setattr(module.SESSION, 'post', lambda *_args, **_kwargs: Response())

    with pytest.raises(module.OverpassUnavailable) as exc:
        module._post_overpass('https://overpass.kumi.systems/api/interpreter', 'q')

    assert exc.value.cooldown_seconds == module.RATE_LIMIT_COOLDOWN_SECONDS


def test_pagination_stops_when_a_page_repeats(monkeypatch):
    module = load_module()
    monkeypatch.setattr(module.time, 'sleep', lambda *_args, **_kwargs: None)
    pages = [
        ([{'id': 'a'}], 500),
        ([{'id': 'a'}], 500),
        ([{'id': 'b'}], 500),
    ]

    records = module._collect_paged_records(lambda page: pages[page], max_pages=10)

    assert records == [{'id': 'a'}]


def test_pagination_stops_at_max_pages(monkeypatch):
    module = load_module()
    monkeypatch.setattr(module.time, 'sleep', lambda *_args, **_kwargs: None)

    records = module._collect_paged_records(
        lambda page: ([{'id': page}], 10000),
        max_pages=3,
    )

    assert [row['id'] for row in records] == [0, 1, 2]


def test_deadline_does_not_call_overpass(monkeypatch):
    module = load_module()
    module._fetch_deadline_at = module.time.monotonic() - 1
    calls = []
    monkeypatch.setattr(module, '_post_overpass', lambda *_args, **_kwargs: calls.append(1))

    with pytest.raises(module.FetchDeadlineReached):
        module._fetch_overpass_filtered('[out:json];', 'FR')

    assert calls == []


def _shop(**overrides):
    item = {
        'id': 'x',
        'name': 'Testgård',
        'country': 'Norway',
        'region': None,
        'municipality': 'Ulvik',
        'products': [],
        'website': None,
        'lat': 60.5,
        'lon': 6.9,
        'address': None,
        'source': None,
    }
    item.update(overrides)
    return item


def test_clean_text_repairs_mojibake_entities_and_controls():
    module = load_module()

    assert module.clean_shop_record({'name': 'VÃ¥rsol gartneri'})['name'] == 'Vårsol gartneri'
    assert module.clean_shop_record({'name': 'KjÃ¦rland gÃ¥rdsbutikk'})['name'] == 'Kjærland gårdsbutikk'
    assert module.clean_shop_record({'name': 'Caf&#233; &amp; G&#229;rd'})['name'] == 'Café & Gård'
    assert module.clean_shop_record({'address': 'Stolt Mat AS\r\n\r\nSjøholtvegen 11'})['address'] == 'Stolt Mat AS Sjøholtvegen 11'
    assert module.clean_shop_record({'name': 'Wenche`s Bakeri AS'})['name'] == "Wenche's Bakeri AS"
    assert module.clean_shop_record({'name': 'Øvre Lekve'})['name'] == 'Øvre Lekve'
    assert module.clean_shop_record({'name': 'SÃ©choir Ã\u00a0 morue'})['name'] == 'Séchoir à morue'
    assert module.clean_shop_record({'name': 'DYSTER G\u00c3\u2026RD'})['name'] == 'DYSTER GÅRD'
    assert module.clean_shop_record({'municipality': '\u00c3\u2026S'})['municipality'] == 'ÅS'
    assert module.clean_shop_record({'name': 'Ã\u00ff'})['name'] == 'Ã\u00ff'


def test_hardanger_lokalmat_and_hanen_merge_to_one_shop():
    module = load_module()
    module.reset_quality_report()
    lokalmat = _shop(
        id='lokalmat_11230',
        name='Hardanger Saft og Siderfabrikk',
        products=['Drikkevarer'],
        lat=60.574374,
        lon=6.956612,
        address='Øvre Lekve 17',
        source='https://www.lokalmat.no/produsenter/hardanger-saft-og-siderfabrikk-as/',
    )
    hanen = _shop(
        id='hanen_4074',
        name='Hardanger saft og siderfabrikk AS',
        website='https://www.hardangersider.no',
        lat=60.574256,
        lon=6.956374,
        address='Øvre Lekve 17',
        source='https://www.hanen.no/bedrift/hardanger-saft-og-siderfabrikk-as/',
    )

    merged = module.merge_cross_source([lokalmat, hanen])

    assert len(merged) == 1
    assert merged[0]['id'] == 'hanen_4074'
    assert merged[0]['website'] == 'https://www.hardangersider.no'
    assert merged[0]['products'] == ['Drikkevarer']
    assert {str(source['id']) for source in merged[0]['sources']} == {'hanen_4074', 'lokalmat_11230'}


def test_same_name_far_apart_does_not_merge():
    module = load_module()
    south = _shop(id=9385768348, name='Haugen gård', municipality=None, lat=59.7579, lon=9.5845)
    north = _shop(
        id='hanen_848',
        name='Haugen Gård',
        municipality='Kvål',
        lat=63.26,
        lon=10.41,
        source='https://www.hanen.no/bedrift/haugen/',
    )

    merged = module.merge_cross_source([south, north])

    assert {item['id'] for item in merged} == {9385768348, 'hanen_848'}
    assert all('sources' not in item for item in merged)


def test_kjerland_spelling_and_valmsnes_subset_merge_when_close():
    module = load_module()
    kjerland = module.merge_cross_source([
        _shop(id=4348427927, name='Kjerland Gardsbutikk', municipality='Voss', lat=60.53072, lon=6.73483),
        _shop(id='manual_kjaerland_gardsbutikk', name='Kjærland gårdsbutikk', municipality='Voss', lat=60.53072, lon=6.73483),
    ])
    assert len(kjerland) == 1
    assert kjerland[0]['id'] == 'manual_kjaerland_gardsbutikk'

    valmsnes = module.merge_cross_source([
        _shop(
            id='lokalmat_11068',
            name='Valmsnes gård',
            municipality='Osen',
            lat=61.250179,
            lon=11.744697,
            address='Valmen 54',
        ),
        _shop(
            id='hanen_4398',
            name='Valmsnes gårdsmeieri',
            municipality='Osen',
            lat=61.25018,
            lon=11.74470,
            address='Valmen 54',
            website='https://www.valmsnes.no',
            source='https://www.hanen.no/bedrift/valmsnes-gaardsmeieri/',
        ),
    ])
    assert len(valmsnes) == 1
    assert valmsnes[0]['website'] == 'https://www.valmsnes.no'


def test_phone_or_domain_does_not_merge_distant_shops():
    module = load_module()
    near = module.merge_cross_source([
        _shop(id='lokalmat_1', name='Solvang gård', lat=60.0, lon=10.0, phone='900 11 222'),
        _shop(id='hanen_1', name='Solvang', lat=60.008, lon=10.0, phone='+47 90011222', source='https://www.hanen.no/bedrift/solvang/'),
    ])
    assert len(near) == 1

    far = module.merge_cross_source([
        _shop(id='lokalmat_1', name='Solvang gård', lat=60.0, lon=10.0, website='https://solvang.example'),
        _shop(id='hanen_1', name='Solvang gård', lat=63.0, lon=10.0, website='https://www.solvang.example'),
    ])
    assert len(far) == 2


def test_facebook_domain_is_not_an_identity():
    module = load_module()
    merged = module.merge_cross_source([
        _shop(id='lokalmat_1', name='Bakken gård', lat=60.0, lon=10.0, website='https://facebook.com/bakken'),
        _shop(id='hanen_1', name='Elven gård', lat=60.001, lon=10.0, website='https://facebook.com/elven'),
    ])
    assert len(merged) == 2


def test_swapped_and_placeholder_coordinates_are_repaired():
    module = load_module()
    swapped = module.repair_shop_coordinates(_shop(
        id='hanen_4390',
        name='Spireriet',
        lat=10.125665,
        lon=59.042701,
        address='Østbyveien 144',
        municipality='Larvik',
    ))
    assert swapped['lat'] == 59.042701
    assert swapped['lon'] == 10.125665

    def geocoder(address, place):
        assert 'Tregdeveien 58' in address
        return (58.03173587586031, 7.509313016854909)

    placeholder = module.repair_shop_coordinates(
        _shop(id='hanen_4413', name='Jåbekk Gård AS', lat=58.0, lon=7.0, address='Tregdeveien 58', municipality='Mandal'),
        geocoder=geocoder,
    )
    assert placeholder['lat'] == 58.03173587586031
    assert placeholder['lon'] == 7.509313016854909


def test_reina_coordinate_override_replaces_the_bad_lokalmat_pin():
    module = load_module()
    repaired = module.repair_shop_coordinates(_shop(
        id='lokalmat_11863',
        name='Reina Fruktgård',
        lat=61.1209689,
        lon=10.4530406,
        address='Gardvegen 30',
        municipality='HJELSET',
    ))
    assert repaired['lat'] == 62.7806277872117
    assert repaired['lon'] == 7.489477617897127


def test_kartverket_hit_requires_the_same_house_number():
    module = load_module()
    hits = [
        {'adressetekst': 'Tregdeveien 580', 'poststed': 'MANDAL', 'kommunenavn': 'LINDESNES', 'lat': 58.01, 'lon': 7.57},
        {'adressetekst': 'Tregdeveien 58', 'poststed': 'MANDAL', 'kommunenavn': 'LINDESNES', 'lat': 58.0317, 'lon': 7.5093},
        {'adressetekst': 'Gamle Tregdevei 58', 'poststed': 'MANDAL', 'kommunenavn': 'LINDESNES', 'lat': 58.0104, 'lon': 7.5482},
    ]
    chosen = module._quality.pick_address_hit('Tregdeveien 58', hits, 'Mandal')
    assert chosen['adressetekst'] == 'Tregdeveien 58'


def test_closed_osm_shop_is_removed_unless_another_source_is_active():
    module = load_module()
    module.reset_quality_report()
    closed = _shop(
        id=100,
        name='Nedlagt gård',
        permanently_closed=True,
        closure_reason='OSM opening_hours=closed',
    )
    assert module.merge_cross_source([closed]) == []

    active = _shop(
        id='hanen_9',
        name='Nedlagt gård',
        source='https://www.hanen.no/bedrift/nedlagt/',
        website='https://nedlagt.example',
    )
    kept = module.merge_cross_source([closed, active])
    assert len(kept) == 1
    assert kept[0]['id'] == 'hanen_9'
    assert kept[0].get('permanently_closed') is None
    assert module._quality.quality_report()['closure_conflicts']


def test_osm_closure_tags_and_source_flags():
    module = load_module()
    assert module.osm_closure_reason({'disused:shop': 'farm', 'name': 'Gammel'}) == 'OSM disused:shop=farm'
    assert module.osm_closure_reason({'opening_hours': 'closed'}) == 'OSM opening_hours=closed'
    assert module.osm_closure_reason({'opening_hours': 'Mo-Fr 10:00-16:00'}) is None
    assert module.source_record_closure_reason({'status': 'closed'}, 'Lokalmat') == 'Lokalmat status=closed'
    assert module.source_record_closure_reason({'status': 'approved'}, 'Lokalmat') is None
    assert module.source_record_closure_reason({'active': False}, 'Hanen') == 'Hanen active=False'


def test_reviewed_other_country_ids_stay_excluded():
    module = load_module()
    assert module._quality.is_excluded_other_source({'id': 4359591109, 'name': 'Systembolaget'})
    assert module._quality.is_excluded_other_source({'id': '41530300', 'name': 'Feskekörka'})
    assert module._quality.is_excluded_other_source({'id': 761293929, 'name': 'Winemark'})
    assert not module._quality.is_excluded_other_source({'id': 457300586, 'name': 'Brunneby Musteri'})
    assert not module.is_excluded_source({'id': 4359591109, 'name': 'Systembolaget'})
    kept = module._drop_excluded_other('SE', [
        {'id': 4359591109, 'name': 'Systembolaget'},
        {'id': 457300586, 'name': 'Brunneby Musteri'},
    ])
    assert [item['name'] for item in kept] == ['Brunneby Musteri']
    norway = module._drop_excluded_other('NO', [{'id': 4359591109, 'name': 'Systembolaget'}])
    assert norway[0]['name'] == 'Systembolaget'


def test_excluded_non_farm_is_not_prepared_into_norway():
    module = load_module()
    littbonde = _shop(
        id=14101855902,
        name='Littbonde',
        lat=59.91,
        lon=10.75,
        website='https://littbonde.no/',
    )
    prepared = module.prepare_norway_items([littbonde], geocoder=None)
    assert all(str(item['id']) != '14101855902' for item in prepared)
    assert any(str(item.get('id')) == '14070744101' for item in prepared)


def test_norway_directory_seeds_survive_nightly_merge_and_keep_directory_sources(monkeypatch):
    monkeypatch.setenv('FARMSHOP_SKIP_GEOCODE', '1')
    module = load_module()
    seeds = module.NORWAY_DIRECTORY_SEEDS
    assert len(seeds) == 112
    assert len({item['id'] for item in seeds}) == 112

    seed = next(item for item in seeds if item['id'] == 'manual_bondens_kolonial_kristiansand')
    duplicate = _shop(
        id='hanen_999001',
        name='Bondens Kolonial AS',
        region='Agder',
        municipality='Kristiansand',
        products=['Ost'],
        website='https://www.example-not-seed.no/',
        lat=seed['lat'] + 0.0003,
        lon=seed['lon'],
        address='Annen vei 2',
        source='https://www.hanen.no/bedrift/bondens-kolonial/',
    )
    merged = module._apply_norway_municipality_policy([duplicate], [], [])

    rows = [row for row in merged if 'bondens kolonial' in (row.get('name') or '').lower()]
    assert len(rows) == 1
    kept = rows[0]
    assert kept['id'] == seed['id']
    assert kept['name'] == seed['name']
    assert kept['address'] == seed['address']
    assert kept['lat'] == seed['lat']
    assert kept['lon'] == seed['lon']
    assert kept['sales_channel'] == ['gardsbutikk']
    assert kept['seasonal'] == 'yes'
    assert 'Ost' in kept['products']
    kinds = {entry.get('kind') for entry in kept.get('sources') or []}
    assert 'directory:Tuni' in kinds
    assert 'hanen' in kinds

    output_ids = {str(row.get('id')) for row in merged}
    assert all(item['id'] in output_ids for item in seeds)

    # The next nightly load already contains the seed, then appends it again.
    again = module.merge_cross_source([dict(seed), dict(seed)])
    assert len(again) == 1
    again_kinds = [entry.get('kind') for entry in again[0].get('sources') or []]
    assert 'directory:Tuni' in again_kinds
    assert again[0]['sales_channel'] == seed['sales_channel']
    assert again[0]['seasonal'] == seed['seasonal']


def test_owner_requested_haugerud_fabro_and_johnys_survive_nightly_merge(monkeypatch):
    monkeypatch.setenv('FARMSHOP_SKIP_GEOCODE', '1')
    module = load_module()
    seeds = {item['id']: item for item in module.NORWAY_DIRECTORY_SEEDS}
    haugerud = seeds['manual_haugerud_gaard_ovre_eiker']
    assert haugerud['lat'] == 59.734824
    assert haugerud['lon'] == 9.952204
    assert haugerud['address'] == 'Haugerudveien 17, 3302 Hokksund'
    assert haugerud['website'] == 'https://haugerudregenerativ.no/om-haugerud-gard/'
    fabro = seeds['manual_fabro_hage_oslo']
    assert fabro['name'] == 'Fåbro Hage'
    assert fabro['address'] == 'Mustads vei 12, 0283 Oslo'
    assert fabro['lat'] == 59.919454
    assert fabro['lon'] == 10.630777
    assert fabro['website'] == 'https://ccvest.no/event/gardsmarked-i-fabro-hage-7/'
    assert 'u-reist.no' not in (fabro.get('website') or '')
    johnys = next(item for item in module.NORWAY_MANUAL_SEEDS if item['id'] == 'manual_asker_johnys_pies')
    assert johnys['name'] == "Johny's Pies"
    assert johnys['municipality'] == 'Asker'
    assert "johny's pies" in module.NORWAY_ASKER_ALLOWED_NAMES
    assert '14093764801' not in module._quality.NORWAY_EXCLUDED_SOURCE_IDS

    osm_johnys = _shop(
        id=14093764801,
        name="Johny's Pies",
        municipality='Klokkarstua',
        region='Akershus',
        lat=59.6159055,
        lon=10.4679639,
        website='https://johnyspies.no/',
        address='Nordjordet 2, 3490 Klokkarstua',
        source='https://www.openstreetmap.org/node/14093764801',
    )
    merged = module._apply_norway_municipality_policy(
        [osm_johnys, dict(haugerud)],
        [dict(haugerud)],
        [dict(haugerud)],
    )
    kept_haugerud = [row for row in merged if row.get('id') == 'manual_haugerud_gaard_ovre_eiker' or row.get('name') == 'Haugerud Gård']
    assert len(kept_haugerud) == 1
    assert kept_haugerud[0]['lat'] == 59.734824
    assert kept_haugerud[0]['lon'] == 9.952204
    assert kept_haugerud[0]['address'] == 'Haugerudveien 17, 3302 Hokksund'
    kept_fabro = next(row for row in merged if row.get('id') == 'manual_fabro_hage_oslo')
    assert kept_fabro['name'] == 'Fåbro Hage'
    kept_johnys = [row for row in merged if "johny" in (row.get('name') or '').lower()]
    assert len(kept_johnys) == 1
    assert kept_johnys[0]['municipality'] == 'Asker'
    assert kept_johnys[0]['lat'] == 59.615906
    assert kept_johnys[0]['lon'] == 10.467964
    assert kept_johnys[0]['address'] == 'Nordjordet 2, 3490 Klokkarstua'
    assert kept_johnys[0]['website'] == 'https://johnyspies.no/'
    osm_fabro = _shop(
        id=14172616715,
        name='Fåbro Hage',
        municipality='Oslo',
        region='Oslo',
        lat=59.9194541,
        lon=10.6307771,
        website='https://www.u-reist.no/ureist-i-faabrohage/',
        source='https://www.openstreetmap.org/node/14172616715',
    )
    fabro_merged = module._apply_norway_municipality_policy([osm_fabro], [], [])
    kept_fabro_merge = [row for row in fabro_merged if row.get('name') == 'Fåbro Hage']
    assert len(kept_fabro_merge) == 1
    assert kept_fabro_merge[0]['website'] == 'https://ccvest.no/event/gardsmarked-i-fabro-hage-7/'
    assert 'u-reist.no' not in (kept_fabro_merge[0].get('website') or '')


def test_owner_requested_folkedal_shops_keep_websites_and_source(monkeypatch):
    monkeypatch.setenv('FARMSHOP_SKIP_GEOCODE', '1')
    module = load_module()
    expected = {
        'manual_larsastova_voss': 'https://larsastova.no/',
        'manual_mosstovo_bakst_voss': 'http://www.mosstovobakst.no/',
    }
    seeds = {item['id']: item for item in module.NORWAY_DIRECTORY_SEEDS}
    items = []
    cache = {'version': 1, 'results': {}}
    for ident, website in expected.items():
        seed = seeds[ident]
        assert seed['website'] == website
        assert seed['municipality'] == 'Voss'
        assert seed['region'] == 'Vestland'
        assert seed['sales_channel'] == ['gardsbutikk']
        assert seed['country'] == 'Norway'
        kinds = {entry.get('kind') for entry in seed.get('sources') or []}
        assert 'manual:owner-request-2026-12-05' in kinds
        again = module.merge_cross_source([dict(seed), dict(seed)])
        assert len(again) == 1
        again_kinds = {entry.get('kind') for entry in again[0].get('sources') or []}
        assert 'manual:owner-request-2026-12-05' in again_kinds
        assert again[0]['website'] == website
        items.append(dict(seed))
        cache['results'][module._website_checks.cache_key(website)] = {
            'verdict': 'ok',
            'reason': 'ok',
            'final_url': website,
            'checked_at': '2026-12-05T17:20:00Z',
        }

    kept = module._website_checks.clear_dead_websites(items, cache)
    assert [item['website'] for item in kept] == list(expected.values())


def test_eidfjord_closures_and_cached_dead_websites_survive_the_merge(monkeypatch, tmp_path):
    monkeypatch.setenv('FARMSHOP_SKIP_GEOCODE', '1')
    monkeypatch.delenv('FARMSHOP_WEBSITE_CHECK_SECONDS', raising=False)
    module = load_module()
    cache_path = tmp_path / 'norway_website_checks.json'
    module._website_checks.CACHE_PATH = cache_path
    module._website_checks.save_cache({
        'version': 1,
        'results': {
            module._website_checks.cache_key('https://gone.example/'): {
                'verdict': 'dead',
                'reason': 'HTTP 404',
                'final_url': 'https://gone.example/',
                'checked_at': '2026-12-05T00:00:00Z',
            },
            module._website_checks.cache_key('https://alive.example/'): {
                'verdict': 'ok',
                'reason': 'ok',
                'final_url': 'https://alive.example/',
                'checked_at': '2026-12-05T00:00:00Z',
            },
        },
    })

    incoming = [
        _shop(
            id='osm_fjak_dup',
            name='Fjaak sjokolade',
            municipality='Eidfjord kommune',
            address='Kvednavegen 4',
            lat=60.50,
            lon=7.20,
            website='https://fjak.example/',
        ),
        _shop(
            id='lokalmat_10764',
            name='Fjåk sjokolade',
            municipality='Eidfjord',
            address='Kvednavegen 4',
            lat=60.466629,
            lon=7.0685183,
            website='https://www.lokalmat.no/produsenter/fjaak-sjokolade/',
        ),
        _shop(
            id='osm_fjak_oslo',
            name='Fjåk sjokolade',
            municipality='Oslo',
            address='Karl Johans gate 1',
            lat=59.91,
            lon=10.75,
            website='https://alive.example/',
        ),
        _shop(
            id='osm_fjak_finneidfjord',
            name='Fjåk sjokolade',
            municipality='Finneidfjord',
            address='Kvednavegen 4',
            lat=67.12,
            lon=15.01,
            website='https://alive.example/',
        ),
        _shop(
            id='osm_draopar_dup',
            name='Draopar',
            municipality='Øvre Eidfjord',
            address='Traavegen 11',
            lat=60.4593,
            lon=7.0746,
            website='https://draopar.example/',
        ),
        _shop(
            id='organic_debio_28212',
            name='Hardanger Bieri',
            municipality='Øvre Eidfjord',
            lat=60.4216,
            lon=7.1307,
            website='https://True',
        ),
        _shop(
            id='bieri_bergen',
            name='Hardanger Bieri',
            municipality='Bergen',
            address='Strandgaten 1',
            lat=60.39,
            lon=5.32,
            website='https://alive.example/',
        ),
        _shop(
            id='osm_other',
            name='Annen gard',
            municipality='Eidfjord',
            address='Annen veg 1',
            lat=60.45,
            lon=7.08,
            website='https://alive.example/',
        ),
        _shop(
            id='osm_dead',
            name='Død lenke',
            municipality='Voss',
            address='Vossvegen 1',
            lat=60.63,
            lon=6.42,
            website='https://gone.example/',
        ),
    ]

    merged = module._apply_norway_municipality_policy(incoming, [], [])

    assert not any(row.get('id') in {'osm_fjak_dup', 'lokalmat_10764'} for row in merged)
    assert not any(
        row.get('name') in {'Fjåk sjokolade', 'Fjaak sjokolade'} and (row.get('municipality') or '').endswith('Eidfjord')
        for row in merged
    )
    oslo = next(row for row in merged if row.get('id') == 'osm_fjak_oslo')
    assert oslo['name'] == 'Fjåk sjokolade'
    assert oslo['municipality'] == 'Oslo'
    assert oslo['address'] == 'Karl Johans gate 1'
    assert oslo['website'] == 'https://alive.example/'
    assert oslo['lat'] == 59.91
    finneid = next(row for row in merged if row.get('id') == 'osm_fjak_finneidfjord')
    assert finneid['website'] == 'https://alive.example/'
    assert finneid['municipality'] == 'Finneidfjord'

    draopar = [row for row in merged if module._norway_rule_name(row.get('name')) == 'draopar']
    assert draopar
    assert all(row.get('website') is None for row in draopar)
    assert any(row.get('address') == 'Tråavegen 11' for row in draopar)

    bieri = [row for row in merged if row.get('id') == 'organic_debio_28212']
    assert len(bieri) == 1
    assert bieri[0]['website'] is None
    assert bieri[0]['name'] == 'Hardanger Bieri'
    assert bieri[0]['lat'] == 60.4216
    bergen = next(row for row in merged if row.get('id') == 'bieri_bergen')
    assert bergen['website'] == 'https://alive.example/'
    assert bergen['municipality'] == 'Bergen'

    other = next(row for row in merged if row.get('id') == 'osm_other')
    assert other['website'] == 'https://alive.example/'
    assert other['address'] == 'Annen veg 1'
    dead = next(row for row in merged if row.get('id') == 'osm_dead')
    assert dead['website'] is None
    assert dead['name'] == 'Død lenke'
    assert dead['address'] == 'Vossvegen 1'
    assert dead['lat'] == 60.63


class _BlockedResponse:
    def __init__(self, status, body, url):
        self.status_code = status
        self._body_prefix = body if isinstance(body, bytes) else body.encode()
        self.url = url

    def close(self):
        return None


def test_sand_gard_stays_closed_and_kadn_alde_survives_nightly_merge(monkeypatch, tmp_path):
    monkeypatch.setenv('FARMSHOP_SKIP_GEOCODE', '1')
    monkeypatch.delenv('FARMSHOP_WEBSITE_CHECK_SECONDS', raising=False)
    module = load_module()
    facebook = 'https://www.facebook.com/share/1QpzCFponn/'
    blocked = module._website_checks.check_website(
        facebook,
        fetch=lambda _url: _BlockedResponse(403, b'forbidden', facebook),
        attempts=2,
        sleep=lambda _seconds: None,
    )
    assert blocked['verdict'] == 'ok'
    assert blocked['reason'] == 'blokkert'
    challenge = module._website_checks.check_website(
        facebook,
        fetch=lambda _url: _BlockedResponse(
            403,
            b'<html><title>Just a moment...</title>cf-browser-verification</html>',
            facebook,
        ),
        attempts=1,
        sleep=lambda _seconds: None,
    )
    assert challenge['verdict'] == 'ok'
    assert challenge['reason'] == 'blokkert'

    cache_path = tmp_path / 'norway_website_checks.json'
    module._website_checks.CACHE_PATH = cache_path
    module._website_checks.save_cache({
        'version': 1,
        'results': {module._website_checks.cache_key(facebook): blocked},
    })

    seeds = {item['id']: item for item in module.NORWAY_DIRECTORY_SEEDS}
    seed = seeds['manual_kadn_alde_ulvik']
    assert seed['name'] == 'Kàdn & Alde'
    assert seed['address'] == 'Apalvegen 81, 5730 Ulvik'
    assert seed['municipality'] == 'Ulvik'
    assert seed['region'] == 'Vestland'
    assert seed['products'] == ['Bakverk', 'Brød']
    assert seed['website'] == facebook
    assert seed['sales_channel'] == ['gardsbutikk']
    assert seed['seasonal'] == 'unknown'
    assert seed['lat'] == 60.574913
    assert seed['lon'] == 6.940709
    assert 'openingHours' not in seed
    assert 'phone' not in seed
    kinds = {entry.get('kind') for entry in seed.get('sources') or []}
    assert 'manual:issue-86' in kinds
    again = module.merge_cross_source([dict(seed), dict(seed)])
    assert len(again) == 1
    assert again[0]['website'] == facebook
    assert 'manual:issue-86' in {entry.get('kind') for entry in again[0].get('sources') or []}

    neighbors = [
        _shop(id=2412997030, name='Ulvik frukt & cideri', municipality='Ulvik', region='Vestland', lat=60.5757, lon=6.9412),
        _shop(id='hanen_4317', name='Syse Gard', municipality='Ulvik', region='Vestland', address='Apalvegen 104', lat=60.5768, lon=6.9424),
        _shop(id='hanen_4074', name='Hardanger saft og siderfabrikk AS', municipality='Ulvik', region='Vestland', address='Øvre Lekve 17', lat=60.5743, lon=6.9564),
    ]
    separate = module.merge_cross_source([dict(seed), *neighbors])
    assert {str(row.get('id')) for row in separate} == {
        'manual_kadn_alde_ulvik', '2412997030', 'hanen_4317', 'hanen_4074',
    }

    sand_rule = next(rule for rule in module.NORWAY_REMOVED_SHOPS if rule['name'] == 'Sand Gård')
    holmsbu = _shop(
        id=1852898210,
        name='Sand Gård',
        municipality='Asker',
        region='Akershus',
        lat=59.5645078,
        lon=10.4634836,
    )
    ascii_copy = _shop(
        id='osm_sand_copy',
        name='Sand Gard',
        municipality='Asker',
        address='Storengene 4',
        lat=59.5646,
        lon=10.4635,
    )
    hurum_copy = _shop(
        id='osm_sand_hurum',
        name='Sand Gard',
        municipality='Hurum kommune',
        address='Storengene 4',
        lat=59.5636043,
        lon=10.4641891,
    )
    manual_copy = _shop(
        id='manual_asker_sand_gard',
        name='Sand Gård',
        municipality='Asker',
        region='Akershus',
        lat=59.5636043,
        lon=10.4641891,
    )
    postal_copy = _shop(
        id='osm_sand_as',
        name='Sand Gård AS',
        municipality='Asker',
        address='Storengene 4, 3483 Holmsbu',
        lat=59.5644,
        lon=10.4636,
    )
    oslo = _shop(
        id='osm_sand_oslo',
        name='Sand Gård',
        municipality='Oslo',
        address='Karl Johans gate 1',
        lat=59.91,
        lon=10.75,
    )
    nordre = _shop(
        id='hanen_3234',
        name='Nordre Sand Gard',
        municipality='Jevnaker',
        address='Randsfjordvegen 1313',
        lat=60.59076,
        lon=10.34469,
    )
    sanden = _shop(
        id='sanden',
        name='Sanden Gård',
        municipality=None,
        address='Annen vei 1',
        lat=59.5645,
        lon=10.4635,
    )
    assert module._matches_norway_shop_rule(holmsbu, sand_rule)
    assert module._matches_norway_shop_rule(ascii_copy, sand_rule)
    assert module._matches_norway_shop_rule(manual_copy, sand_rule)
    assert module._matches_norway_shop_rule(postal_copy, sand_rule)
    assert module._matches_norway_shop_rule(
        _shop(id=1852898210, name='Sand Gård', municipality=None, lat=None, lon=None, address=None),
        sand_rule,
    )
    assert not module._matches_norway_shop_rule(oslo, sand_rule)
    assert not module._matches_norway_shop_rule(nordre, sand_rule)
    assert not module._matches_norway_shop_rule(sanden, sand_rule)
    assert module.is_excluded_source(holmsbu)
    assert module.is_excluded_source(manual_copy)
    assert not module.is_excluded_source(ascii_copy)
    assert not module.is_excluded_source(oslo)

    incoming = [holmsbu, hurum_copy, manual_copy, postal_copy, nordre, sanden, *neighbors]
    merged = module._apply_norway_municipality_policy(incoming, [], [])
    removed_ids = {'1852898210', 'osm_sand_hurum', 'manual_asker_sand_gard', 'osm_sand_as'}
    assert not any(str(row.get('id')) in removed_ids for row in merged)
    kept_nordre = next(row for row in merged if row.get('id') == 'hanen_3234')
    assert kept_nordre['name'] == 'Nordre Sand Gard'
    assert kept_nordre['address'] == 'Randsfjordvegen 1313'
    kept_sanden = next(row for row in merged if row.get('id') == 'sanden')
    assert kept_sanden['name'] == 'Sanden Gård'
    assert kept_sanden['address'] == 'Annen vei 1'
    vaerby = next(row for row in merged if row.get('id') == 'manual_asker_vaerby_gard')
    assert vaerby['municipality'] == 'Asker'

    oslo_only = module._apply_norway_municipality_policy([oslo], [], [])
    kept_oslo = next(row for row in oslo_only if row.get('id') == 'osm_sand_oslo')
    assert kept_oslo['address'] == 'Karl Johans gate 1'
    assert kept_oslo['lat'] == 59.91
    assert kept_oslo['lon'] == 10.75

    kadn = next(row for row in merged if row.get('id') == 'manual_kadn_alde_ulvik')
    assert kadn['name'] == 'Kàdn & Alde'
    assert kadn['website'] == facebook
    assert kadn['address'] == 'Apalvegen 81, 5730 Ulvik'
    assert kadn['municipality'] == 'Ulvik'
    assert kadn['region'] == 'Vestland'
    assert kadn['products'] == ['Bakverk', 'Brød']
    assert kadn['lat'] == 60.574913
    assert kadn['lon'] == 6.940709
    assert kadn['sales_channel'] == ['gardsbutikk']
    assert kadn['seasonal'] == 'unknown'
    assert 'openingHours' not in kadn
    for neighbor in neighbors:
        kept = next(row for row in merged if str(row.get('id')) == str(neighbor['id']))
        assert kept['name'] == neighbor['name']


def test_bygdoy_placeholder_is_invalid_and_geocoded_when_addressed():
    module = load_module()
    assert module._looks_valid_coordinate(0.0) is False
    assert module._looks_valid_coordinate_pair(0.0, 10.0) is False
    assert module._looks_valid_coordinate_pair(59.8939224, 10.7149058) is False
    assert module._looks_valid_coordinate_pair(88.25212230713713, 48.90540343018182) is False
    # Swapped Norway pins stay eligible so repair can turn them around.
    assert module._looks_valid_coordinate_pair(10.125665, 59.042701) is True
    assert module._looks_valid_coordinate_pair(60.5, 6.9) is True

    calls = []

    def geocoder(address, place):
        calls.append((address, place))
        return (67.28114179697747, 14.388233387738616)

    pinned = module.repair_shop_coordinates(_shop(
        id='lokalmat_11885',
        name='Arctic Botanics',
        lat=59.8939224,
        lon=10.7149058,
        address='Parkveien 51',
        municipality='BODO',
        region='Nordland',
    ), geocoder=geocoder)
    assert calls == [('Parkveien 51', 'BODO')]
    assert pinned['lat'] == 67.28114179697747
    assert pinned['lon'] == 14.388233387738616

    unplaced = module.repair_shop_coordinates(_shop(
        id='lokalmat_12093',
        name='bakd',
        lat=59.8939224,
        lon=10.7149058,
        address='',
        municipality='Oslo',
    ), geocoder=geocoder)
    assert unplaced is None
    assert calls == [('Parkveien 51', 'BODO')]

    calls.clear()

    def region_geocoder(address, place):
        calls.append(place)
        return (58.97, 5.73)

    module.repair_shop_coordinates(_shop(
        id='lokalmat_x',
        name='Uten kommune',
        lat=59.8939224,
        lon=10.7149058,
        address='Storgata 1',
        municipality=None,
        region='Rogaland',
    ), geocoder=region_geocoder)
    assert calls == ['Rogaland']

    missed = module.repair_shop_coordinates(_shop(
        id='lokalmat_12035',
        name='Jensen Mat',
        lat=59.8939224,
        lon=10.7149058,
        address='Minnestranda 6',
        municipality='MINNESUND',
    ), geocoder=lambda address, place: None)
    assert missed is None


def test_kartverket_letter_and_place_do_not_guess_a_different_address():
    module = load_module()
    assert module._quality.pick_address_hit('Tregdeveien 58', [
        {'adressetekst': 'Tregdeveien 580', 'poststed': 'MANDAL', 'kommunenavn': 'LINDESNES', 'lat': 58.01, 'lon': 7.57},
        {'adressetekst': 'Tregdeveien 58', 'poststed': 'MANDAL', 'kommunenavn': 'LINDESNES', 'lat': 58.0317, 'lon': 7.5093},
        {'adressetekst': 'Gamle Tregdevei 58', 'poststed': 'MANDAL', 'kommunenavn': 'LINDESNES', 'lat': 58.0104, 'lon': 7.5482},
    ], 'Mandal')['adressetekst'] == 'Tregdeveien 58'
    chosen = module._quality.pick_address_hit('Nedre Ånstadvei 13 B', [
        {'adressetekst': 'Nedre Ånstad vei 13A', 'poststed': 'SORTLAND', 'kommunenavn': 'SORTLAND', 'lat': 68.721, 'lon': 15.402},
        {'adressetekst': 'Nedre Ånstad vei 13B', 'poststed': 'SORTLAND', 'kommunenavn': 'SORTLAND', 'lat': 68.72208440491238, 'lon': 15.401892065406834},
    ], 'Sortland')
    assert chosen['adressetekst'] == 'Nedre Ånstad vei 13B'
    assert module._quality.pick_address_hit('Minnestranda 6', [
        {'adressetekst': 'Minnestranda 6A', 'poststed': 'MINNESUND', 'kommunenavn': 'EIDSVOLL', 'lat': 60.3969, 'lon': 11.2316},
    ], 'MINNESUND') is None
    assert module._quality.pick_address_hit('Ringvegen 71 B', [
        {'adressetekst': 'Ringvegen 71', 'poststed': 'TROMSØ', 'kommunenavn': 'TROMSØ', 'lat': 69.698, 'lon': 19.012},
    ], 'Tromsø') is None
    bodo = module._quality.pick_address_hit('Parkveien 51', [
        {'adressetekst': 'Parkveien 51', 'poststed': 'OSLO', 'kommunenavn': 'OSLO', 'lat': 59.917, 'lon': 10.723},
        {'adressetekst': 'Parkveien 51', 'poststed': 'BODØ', 'kommunenavn': 'BODØ', 'lat': 67.28114179697747, 'lon': 14.388233387738616},
    ], 'BODO')
    assert (bodo['lat'], bodo['lon']) == (67.28114179697747, 14.388233387738616)
    honefoss = module._quality.pick_address_hit('Hans Grenadersvei 2', [
        {'adressetekst': 'Hans Grenaders vei 2', 'poststed': 'HØNEFOSS', 'kommunenavn': 'HOLE', 'lat': 60.111274592542806, 'lon': 10.22940192624643},
    ], 'Hønefoss')
    assert honefoss['adressetekst'] == 'Hans Grenaders vei 2'


def test_kartverket_geocode_is_called_for_an_address(monkeypatch):
    module = load_module()
    module._quality._geocode_cache.clear()
    queries = []

    def fake_get(url, params=None, timeout=None, headers=None):
        queries.append(params['sok'])

        class Response:
            def raise_for_status(self):
                return None

            def json(self):
                rows = []
                if params['sok'] in {'Doneheia 74A', 'Doneheia 74A, Mandal'}:
                    rows = [{
                        'adressetekst': 'Doneheia 74A',
                        'postnummer': '4516',
                        'poststed': 'MANDAL',
                        'kommunenavn': 'LINDESNES',
                        'representasjonspunkt': {'lat': 58.024175731354475, 'lon': 7.515790738106211},
                    }]
                return {'adresser': rows, 'metadata': {'totaltAntallTreff': len(rows)}}

        return Response()

    monkeypatch.setattr(module._quality.requests, 'get', fake_get)
    point = module.kartverket_geocode('Doneheia 74A', 'Mandal')
    assert point == (58.024175731354475, 7.515790738106211)
    assert 'Doneheia 74A' in queries or 'Doneheia 74A, Mandal' in queries


def test_rotenegg_style_point_is_dropped():
    module = load_module()
    rotenegg = _shop(
        id='lokalmat_12196',
        name='Rotenegg',
        region='Trøndelag',
        municipality=None,
        lat=88.25212230713713,
        lon=48.90540343018182,
        address=None,
        source='https://www.lokalmat.no/produsenter/rotenegg/',
    )
    prepared = module.prepare_norway_items([rotenegg], geocoder=None)
    assert all(str(item.get('id')) != 'lokalmat_12196' for item in prepared)
    assert module._publish_norway_shop(dict(rotenegg)) is None


def test_listed_norway_duplicates_survive_a_nightly_style_run(monkeypatch, tmp_path):
    monkeypatch.setenv('FARMSHOP_SKIP_GEOCODE', '1')
    monkeypatch.delenv('FARMSHOP_WEBSITE_CHECK_SECONDS', raising=False)
    module = load_module()
    module._website_checks.CACHE_PATH = tmp_path / 'norway_website_checks.json'
    module._website_checks.save_cache({'version': 1, 'results': {}})

    incoming = [
        _shop(id='lokalmat_12359', name='Eiane Gard', municipality='skiftun', region='Rogaland', lat=59.294519588329614, lon=6.291300971928896, address='Indre Ryfylkevegen 914', website='https://www.eianegard.no/', source='https://www.lokalmat.no/produsenter/eiane-gard/'),
        _shop(id='hanen_3944', name='Maison Eiane AS', municipality='SKIFTUN', region='Rogaland', lat=59.294661, lon=6.29134, address='Indre Ryfylkevegen 914', website='https://eianegard.no', source='https://www.hanen.no/bedrift/maison-eiane-as/'),
        _shop(id='hanen_4201', name='Kronen Landhandleri', municipality='Vikersund', region='Buskerud', lat=59.985857, lon=9.978937, address='Jonsrudveien 17', website='https://www.kronens.no', source='https://www.hanen.no/bedrift/kronen-landhandleri/'),
        _shop(id='hanen_3031', name='Kronen Agri', municipality='Vikersund', region='Buskerud', lat=59.985857, lon=9.978937, address='Jonsrudveien 17', website='https://www.kronens.no', source='https://www.hanen.no/bedrift/kronen-agri/'),
        _shop(id='hanen_4380', name='Husøy gård', municipality='Folldal', region='Innlandet', lat=62.125898, lon=10.014824, address='Atndalsvegen 88', website='https://www.facebook.com/profile.php?id=100063679263242', source='https://www.hanen.no/bedrift/husoy-gaard/'),
        _shop(id='hanen_2946', name='JOHAN ODDEN', municipality='Folldal', region='Innlandet', lat=62.125898, lon=10.014824, address='Atndalsvegen 88', source='https://www.hanen.no/bedrift/johan-odden/'),
        _shop(id=8911499116, name='Stavsmarken Gård', municipality=None, lat=65.6506757, lon=11.9061363),
        _shop(id='hanen_3939', name='Stavsmarken Gård og Pølsemakeri', municipality='Vega', lat=65.650645, lon=11.906261, address='Markaveien 34', website='https://stavsmarken.no'),
        _shop(id=13036312166, name='Slettene Hage Café', municipality=None, lat=58.5113478, lon=8.345826, website='https://slettenehage.no/'),
        _shop(id='lokalmat_11744', name='Slettene Hage', municipality='Herefoss', lat=58.511375338037, lon=8.3458349455477, address='Herefossveien 2117'),
        _shop(id='lokalmat_11511', name='Grøndalen gård', municipality=None, region='Akershus', lat=60.045496, lon=11.366533),
        _shop(id='hanen_3322', name='Grøndalen gårdsmeieri', municipality='Auli', lat=60.045524, lon=11.366591, address='Grøndalsveien 17', website='https://www.nyr.no'),
        _shop(id=12078727573, name='Tjamsland Gård', municipality=None, lat=58.3612345, lon=8.2832898, website='https://www.tjamsland.no/gardsbutikk/'),
        _shop(id='hanen_3949', name='Tjamsland gård Martinsen', municipality='Birkeland', lat=58.361479, lon=8.283837, address='Steinsvannsveien 242', website='https://Tjamsland.no'),
        _shop(id='lokalmat_10801', name='Tjamsland Ysteri', municipality=None, region='Agder', lat=58.36079725402867, lon=8.2849792),
        _shop(id=12960873483, name='Myrdal Gård', municipality=None, lat=60.034507, lon=5.6175776, website='https://www.myrdalgard.no/gårdsbutikken'),
        _shop(id='hanen_3916', name='Myrdal Gaard Ysteri AS', municipality='Lundegrend', lat=60.03473, lon=5.61854, address='Myrdalsvegen 202', website='https://Www.myrdalgard.no'),
        _shop(id=11594169569, name='Haneborg gård (tomter mais)', municipality=None, lat=59.6876191, lon=10.674506),
        _shop(id='hanen_4255', name='Haneborg gård', municipality='Drøbak', lat=59.687629, lon=10.675517, address='Haneborg gård Osloveien 160', website='https://tomtermais.no'),
        _shop(id='lokalmat_11566', name='Heier Du Rietz - norsk honning', municipality=None, region='Innlandet', lat=60.31706989999999, lon=10.423153700000057),
        _shop(id='hanen_4259', name='Heier Du Rietz', municipality='Gran', lat=60.317467, lon=10.421931, address='Heierkleiva 18', website='https://www.heierdurietz.no'),
        _shop(id=3112457220, name='Lunde Gaard', municipality=None, lat=61.876078, lon=8.296665),
        _shop(id=9651279469, name='Lunde Gardsmat AS', municipality=None, lat=61.8761229, lon=8.2958688),
        _shop(id='lokalmat_11047', name='Den Sorte Gryte Ysteri & Gårdsmat', municipality='Vestbygd', lat=68.355296, lon=15.508957, address='Vestbygdvegen, 1030'),
        _shop(id='hanen_3760', name='Den Sorte Gryte Ysteri & Gårdsmat', municipality='Vestbygd', lat=68.349003, lon=15.509959, address='Vågehamn'),
        _shop(id='lokalmat_10907', name='Vang Gård', municipality=None, region='Innlandet', lat=60.64148049999999, lon=11.002036599999997),
        _shop(id='hanen_4457', name='Vang Gård Gårdsutsalg', municipality='Skreia', region='Oppland', lat=60.645889, lon=10.997833, address='Totenvegen 1293', website='https://nordrevang.no', phone='90049069'),
        _shop(id='hanen_4125', name='Eplegården Storsand', municipality='Sætre', lat=59.649894, lon=10.596606, address='Børsandveien 1', website='https://www.eple.no'),
        _shop(id='manual_asker_eplegarden_as', name='Eplegården AS', municipality='Asker', region='Akershus', lat=59.6498675, lon=10.5972649, source='https://www.google.com/maps/place/Epleg%C3%A5rden+AS/'),
        _shop(id='hanen_3406', name='Ivar Løne AS - Smalahovetunet Voss', municipality='Skulestadmo', lat=60.692962, lon=6.472726, address='Strandavegen 785', website='https://www.smalahovetunet.no'),
        _shop(id='manual_smalahovetunet_voss', name='Smalahovetunet', municipality='Voss', region='Vestland', lat=60.692962, lon=6.472726),
        _shop(id='lokalmat_12196', name='Rotenegg', region='Trøndelag', lat=88.25212230713713, lon=48.90540343018182),
        _shop(id='lokalmat_12093', name='bakd', municipality='Oslo', lat=59.8939224, lon=10.7149058, address=''),
        _shop(id='hanen_971', name='Åsvang Gård', municipality='Inderøy', region='Trøndelag', lat=63.852735, lon=11.106981, address='Utøyvegen 983'),
        _shop(id=12999340403, name='Kryssgarden', municipality=None, lat=59.0073788, lon=9.9085711),
        _shop(id='lokalmat_10947', name='Noraker Gård', municipality='AURDAL', lat=60.944783, lon=9.3540674, address='Oslovegen 749'),
        _shop(id='hanen_4001', name='Noraker Rakfisk AS', municipality='Aurdal', lat=60.945342, lon=9.353926, website='https://www.noraker.no'),
        _shop(id='lokalmat_10934', name='Bygland Bryggeri', municipality='Bygland', lat=58.0, lon=7.0, address='Austad 84'),
        _shop(id='lokalmat_11653', name='Ose Water AS', municipality='Bygland', lat=58.0001, lon=7.0002, address='Austad 84'),
    ]
    # Real Austad pins are 17 m apart. Keep the fixture inside that neighbourhood
    # without using the 58,7 placeholder, which repair would drop.
    incoming[-2]['lat'] = 58.855
    incoming[-2]['lon'] = 7.755
    incoming[-1]['lat'] = 58.85512
    incoming[-1]['lon'] = 7.75515

    blocked = module.merge_cross_source([
        _shop(id='manual_asker_eplegarden_as', name='Eplegården AS', municipality='Asker', lat=59.6498675, lon=10.5972649),
        _shop(id='hanen_4125', name='Eplegården Storsand', municipality='Asker', lat=59.649894, lon=10.596606, address='Børsandveien 1'),
        _shop(id='manual_smalahovetunet_voss', name='Smalahovetunet', municipality='Voss', lat=60.692962, lon=6.472726),
        _shop(id='hanen_3406', name='Ivar Løne AS - Smalahovetunet Voss', municipality='Voss', lat=60.692962, lon=6.472726, address='Strandavegen 785'),
    ])
    assert {str(row['id']) for row in blocked} == {
        'manual_asker_eplegarden_as', 'hanen_4125', 'manual_smalahovetunet_voss', 'hanen_3406',
    }

    merged = module._apply_norway_municipality_policy(incoming, [], [])
    by_id = {str(row.get('id')): row for row in merged}

    def sources_of(ident):
        return {str(entry.get('id')) for entry in by_id[ident].get('sources') or []}

    assert 'hanen_3944' in by_id and 'lokalmat_12359' not in by_id
    assert 'lokalmat_12359' in sources_of('hanen_3944')
    assert by_id['hanen_4201']['name'] == 'Kronen Landhandleri'
    assert 'hanen_3031' not in by_id and 'hanen_3031' in sources_of('hanen_4201')
    assert by_id['hanen_4380']['name'] == 'Husøy gård'
    assert 'hanen_2946' not in by_id and 'hanen_2946' in sources_of('hanen_4380')
    assert '8911499116' not in by_id and '8911499116' in sources_of('hanen_3939')
    assert by_id['lokalmat_11744']['name'] == 'Slettene Hage'
    assert '13036312166' not in by_id and '13036312166' in sources_of('lokalmat_11744')
    assert 'lokalmat_11511' not in by_id and 'lokalmat_11511' in sources_of('hanen_3322')
    assert '12078727573' not in by_id and 'lokalmat_10801' not in by_id
    assert {'12078727573', 'lokalmat_10801'} <= sources_of('hanen_3949')
    assert '12960873483' not in by_id and '12960873483' in sources_of('hanen_3916')
    assert '11594169569' not in by_id and '11594169569' in sources_of('hanen_4255')
    assert 'lokalmat_11566' not in by_id and 'lokalmat_11566' in sources_of('hanen_4259')
    assert '3112457220' not in by_id and '3112457220' in sources_of('9651279469')
    assert by_id['9651279469']['name'] == 'Lunde Gardsmat AS'
    assert 'lokalmat_11047' not in by_id and 'lokalmat_11047' in sources_of('hanen_3760')
    assert by_id['hanen_3760']['lat'] == 68.349003
    assert by_id['hanen_3760']['address'] == 'Vågehamn'
    assert 'lokalmat_10907' not in by_id and 'lokalmat_10907' in sources_of('hanen_4457')
    assert by_id['hanen_4457']['name'] == 'Vang Gård Gårdsutsalg'
    assert by_id['hanen_4457']['lat'] == 60.64148049999999
    assert by_id['hanen_4457']['address'] == 'Totenvegen 1293'
    assert by_id['hanen_4457']['website'] == 'https://nordrevang.no'
    assert 'lokalmat_10947' not in by_id and 'lokalmat_10947' in sources_of('hanen_4001')

    assert 'hanen_4125' in by_id and 'manual_asker_eplegarden_as' in by_id
    assert 'hanen_4125' not in sources_of('manual_asker_eplegarden_as')
    assert 'manual_asker_eplegarden_as' not in sources_of('hanen_4125')
    assert 'hanen_3406' in by_id and 'manual_smalahovetunet_voss' in by_id
    assert 'hanen_3406' not in sources_of('manual_smalahovetunet_voss')
    assert 'manual_smalahovetunet_voss' not in sources_of('hanen_3406')
    assert 'lokalmat_12196' not in by_id
    assert 'lokalmat_12093' not in by_id
    assert by_id['hanen_971']['name'] == 'Åsvang Gård'
    assert by_id['hanen_971']['lat'] == 63.852735
    assert by_id['hanen_971']['address'] == 'Utøyvegen 983'
    assert 'lokalmat_10934' in by_id and 'lokalmat_11653' in by_id

    # The directory seed and the OSM spelling are the same Helgeroa shop.
    kryss = [row for row in merged if 'kryss' in (row.get('name') or '').lower()]
    assert len(kryss) == 1
    assert kryss[0]['id'] == 'manual_kryssgaarden_helgeroa_larvik_larvik'


def test_grocery_osm_ids_are_excluded_and_asvang_stays(monkeypatch):
    monkeypatch.setenv('FARMSHOP_SKIP_GEOCODE', '1')
    module = load_module()
    groceries = [
        (1215970477, 'Nordbygata dagligvare', 59.9130324, 10.7652544),
        (3650497113, 'All In One', 59.9132334, 10.7653029),
        (2110528993, 'Sagene Torg', 59.93781, 10.754304),
        (113600276, 'Sagene Frukt & Grønt', 59.937955, 10.7544815),
        (111470417, 'Torvet', 58.8691141, 9.4115849),
    ]
    excluded = {str(ident) for ident, *_rest in groceries}
    assert excluded <= module._quality.NORWAY_EXCLUDED_SOURCE_IDS
    assert 'hanen_971' not in module._quality.NORWAY_EXCLUDED_SOURCE_IDS

    asvang = _shop(
        id='hanen_971',
        name='Åsvang Gård',
        municipality='Inderøy',
        region='Trøndelag',
        lat=63.852735,
        lon=11.106981,
        address='Utøyvegen 983',
        website='https://www.facebook.com/Aasvanggaard',
        source='https://www.hanen.no/bedrift/aasvang-gaard/',
    )
    incoming = [asvang] + [
        _shop(id=ident, name=name, region='Oslo', lat=lat, lon=lon, source=f'https://www.openstreetmap.org/node/{ident}')
        for ident, name, lat, lon in groceries
    ]
    # A same-name copy with another id must stay. Only the listed OSM ids go.
    incoming.append(_shop(id='other_torvet', name='Torvet', municipality='Oslo', lat=59.91, lon=10.75))
    merged = module._apply_norway_municipality_policy(incoming, [], [])
    ids = {str(row.get('id')) for row in merged}
    assert excluded.isdisjoint(ids)
    assert module.is_excluded_source({'id': 1215970477, 'name': 'Nordbygata dagligvare'})
    assert module.is_excluded_source({'id': 'other', 'sources': [{'id': '113600276'}]})
    kept = next(row for row in merged if str(row.get('id')) == 'hanen_971')
    assert kept['name'] == 'Åsvang Gård'
    assert kept['lat'] == 63.852735
    assert kept['lon'] == 11.106981
    assert kept['address'] == 'Utøyvegen 983'
    assert kept['municipality'] == 'Inderøy'
    other = next(row for row in merged if row.get('id') == 'other_torvet')
    assert other['name'] == 'Torvet'
    assert other['lat'] == 59.91


def test_weekly_owner_merges_exclusions_and_een_gard_survive_nightly_run(monkeypatch):
    monkeypatch.setenv('FARMSHOP_SKIP_GEOCODE', '1')
    module = load_module()
    excluded = {
        'lokalmat_12514',
        'lokalmat_12520',
        'lokalmat_11930',
        'lokalmat_12281',
        '14203397831',
        '14174901821',
        'lokalmat_11275',
        'lokalmat_11142',
    }
    assert excluded <= module._quality.NORWAY_EXCLUDED_SOURCE_IDS

    een_seed = next(item for item in module.NORWAY_MANUAL_SEEDS if item['id'] == 'manual_een_gard_voss')
    voss_seed = next(item for item in module.NORWAY_MANUAL_SEEDS if item['id'] == 'manual_voss_gardsmat')
    assert een_seed['address'] == 'Ænsmoen 64, 5710 Skulestadmo'
    assert een_seed['lat'] == 60.66840
    assert een_seed['lon'] == 6.44081
    assert een_seed['source'] == 'https://eengard.no'
    assert voss_seed['source'] == 'https://www.visitvoss.no/voss-gardsmat-ullestadteigen'
    assert voss_seed['lat'] == 60.6000992
    assert voss_seed['lon'] == 6.3502497

    incoming = [
        _shop(id=7858461085, name='Egge Gård', municipality=None, lat=59.8152196, lon=10.2207988, website=None, address=None),
        _shop(
            id='lokalmat_11027',
            name='Egge Gård',
            municipality='LIER',
            region='Buskerud',
            lat=59.81,
            lon=10.22,
            address='Baneveien 16',
            phone='94094085',
            source='https://www.lokalmat.no/produsenter/egge-gard/',
        ),
        _shop(id=14175883125, name='Eplet', municipality=None, lat=61.3017945, lon=7.2435933),
        _shop(
            id='lokalmat_11795',
            name='Eplet',
            municipality='Solvorn',
            region='Vestland',
            lat=61.3,
            lon=7.2,
            address='Haugen 15a',
            phone='41649469',
            source='https://www.lokalmat.no/produsenter/eplet/',
        ),
        _shop(
            id='hanen_4385',
            name='Eplet Bed & Apple',
            municipality='Solvorn',
            region='Vestland',
            lat=61.302938,
            lon=7.227077,
            address='Eplet',
            website='https://www.eplet.no',
            phone='416 49 469',
            source='https://www.hanen.no/bedrift/eplet-bed-and-apple/',
        ),
        _shop(id='lokalmat_12514', name='Cookieverket', municipality='Os', lat=60.1418147, lon=5.4335326),
        _shop(id='lokalmat_12520', name='J2 Kimchi', municipality='OSLO', lat=59.923779866252396, lon=10.731110019029934),
        _shop(id='lokalmat_11930', name='Kjøkkensjefen AS', municipality=None, lat=69.67718785586099, lon=18.931129006684447),
        _shop(id='lokalmat_12281', name='Veiholmen Handel', municipality='Smøla', lat=63.51880240000001, lon=7.9539877),
        _shop(id=14203397831, name='Vingarden på Jølst', municipality=None, lat=61.5421922, lon=6.3407339),
        _shop(id=14174901821, name='Unas mat av kjærlighet', municipality=None, lat=59.347128, lon=10.685235),
        _shop(id='lokalmat_11275', name='Tya Bryggeri', municipality='Øvre Årdal', lat=61.31041680000001, lon=7.805371999999999),
        _shop(id='lokalmat_11142', name='Lillehammer Bryggeri AS', municipality='Lillehammer', lat=61.115271, lon=10.466231),
        _shop(
            id='manual_een_gard_voss',
            name='Een gard',
            municipality='Voss',
            region='Vestland',
            lat=60.6000992,
            lon=6.3502497,
            address=None,
            source='https://www.lokalmat.no/produsenter/voss-gardsmat/',
        ),
        _shop(
            id='manual_voss_gardsmat',
            name='Voss gardsmat',
            municipality='Voss',
            region='Vestland',
            lat=60.6000992,
            lon=6.3502497,
            address=None,
            source='https://www.lokalmat.no/produsenter/voss-gardsmat/',
        ),
        _shop(
            id='lokalmat_12216',
            name='Brødrene Freberg DA',
            municipality='Nøtterøy',
            region='Vestfold',
            lat=59.21567467710877,
            lon=10.397602158275514,
            address='Tenvikveien 11',
            phone='90090726',
            website=None,
            source='https://www.lokalmat.no/produsenter/brodrene-freberg-da/',
        ),
        _shop(
            id='lokalmat_11274',
            name='Hvasser asparges fra Frebergs',
            municipality=None,
            region='Vestfold',
            lat=59.21567289999999,
            lon=10.39760750000005,
            address='',
            phone='97639223',
            website=None,
            source='https://www.lokalmat.no/produsenter/hvasser-asparges-fra-frebergs/',
        ),
        _shop(
            id='hanen_3949',
            name='Tjamsland gård Martinsen',
            municipality='Birkeland',
            region='Agder',
            lat=58.36079725402867,
            lon=8.2849792,
            address='Steinsvannsveien 242',
            website='https://Tjamsland.no',
        ),
    ]
    merged = module._apply_norway_municipality_policy(incoming, incoming, incoming)
    by_id = {str(row.get('id')): row for row in merged}

    def sources_of(ident):
        return {str(entry.get('id')) for entry in by_id[ident].get('sources') or []}

    assert 'lokalmat_11027' not in by_id
    assert '7858461085' in by_id
    assert 'lokalmat_11027' in sources_of('7858461085')
    assert by_id['7858461085']['address'] == 'Baneveien 16, 3405 Lier'
    assert by_id['7858461085']['lat'] == 59.815023
    assert by_id['7858461085']['lon'] == 10.221217
    assert by_id['7858461085']['website'] == 'https://egge.as/'

    assert 'lokalmat_11795' not in by_id and '14175883125' not in by_id
    assert 'hanen_4385' in by_id
    assert {'lokalmat_11795', '14175883125'} <= sources_of('hanen_4385')
    assert by_id['hanen_4385']['name'] == 'Eplet Bed & Apple'
    assert by_id['hanen_4385']['address'] == 'Haugen 15A, 6879 Solvorn'
    assert by_id['hanen_4385']['lat'] == 61.301800
    assert by_id['hanen_4385']['lon'] == 7.243652
    assert by_id['hanen_4385']['website'] == 'https://www.eplet.no'

    assert excluded.isdisjoint(by_id)
    een_rows = [row for row in merged if row.get('id') == 'manual_een_gard_voss']
    assert len(een_rows) == 1
    assert een_rows[0]['address'] == 'Ænsmoen 64, 5710 Skulestadmo'
    assert een_rows[0]['lat'] == 60.66840
    assert een_rows[0]['lon'] == 6.44081
    assert een_rows[0]['source'] == 'https://eengard.no'
    assert by_id['manual_voss_gardsmat']['source'] == 'https://www.visitvoss.no/voss-gardsmat-ullestadteigen'
    assert by_id['manual_voss_gardsmat']['lat'] == 60.6000992
    assert by_id['manual_voss_gardsmat']['lon'] == 6.3502497
    assert 'lokalmat_11274' not in by_id
    assert 'lokalmat_12216' in by_id
    assert 'lokalmat_11274' in sources_of('lokalmat_12216')
    assert by_id['lokalmat_12216']['name'] == 'Brødrene Freberg DA'
    assert by_id['lokalmat_12216']['address'] == 'Tenvikveien 11'
    assert by_id['lokalmat_12216']['lat'] == 59.21567467710877
    assert by_id['lokalmat_12216']['lon'] == 10.397602158275514
    assert by_id['lokalmat_12216']['phone'] == '90090726'
    assert by_id['lokalmat_12216']['website'] is None
    assert by_id['hanen_3949']['name'] == 'Tjamsland gård Martinsen'
    assert by_id['hanen_3949']['address'] == 'Steinsvannsveien 242'


def test_jatta_placeholder_geocode_merges_with_the_stavanger_pin():
    module = load_module()

    def geocoder(address, place):
        assert 'Rogstadmyrå 21b' in address
        assert place == 'Stavanger'
        return (58.91659866856699, 5.703629448313262)

    rows = module.prepare_norway_items([
        _shop(id='lokalmat_11397', name='Jåttå gårdsbryggeri AS', municipality='Stavanger', lat=58.9163313, lon=5.703896600000007, address='Rogstadmyrå 21b'),
        _shop(id='lokalmat_12049', name='Jåttå Gårdsbryggeri AS', municipality='Stavanger', lat=59.8939224, lon=10.7149058, address='Rogstadmyrå 21b'),
    ], geocoder=geocoder)
    jatta = [row for row in rows if 'gårdsbryggeri' in (row.get('name') or '').lower()]
    assert len(jatta) == 1
    assert jatta[0]['id'] == 'lokalmat_11397'
    assert {str(entry.get('id')) for entry in jatta[0]['sources']} == {'lokalmat_11397', 'lokalmat_12049'}
    assert jatta[0]['lat'] == 58.9163313

