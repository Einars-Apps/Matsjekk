#!/usr/bin/env python3
"""Refresh the Norway farm-shop website cache.

The nightly fetch applies this cache after it merges sources, and only spends
a short budget on URLs that are not cached yet. Run this script for a full
pass. It does not fail the process when individual hosts time out.

Usage:
  python tools/check_farmshop_websites.py
  python tools/check_farmshop_websites.py --seconds 900 --max-age-days 0
"""
import argparse
import json
import sys
from pathlib import Path

import norway_website_check as checks

ROOT = Path(__file__).resolve().parents[1]
NO_FILE = ROOT / 'docs' / 'data' / 'farmshops_by_country' / 'no.json'


def _websites(items):
    found = []
    for item in items:
        website = (item.get('website') or '').strip()
        if website:
            found.append(website)
    return found


def main():
    parser = argparse.ArgumentParser(description='Check Norwegian farm-shop websites and update the cache.')
    parser.add_argument('--seconds', type=int, default=900, help='Stop after this many seconds. Default 900.')
    parser.add_argument('--max-age-days', type=int, default=0, help='0 rechecks every URL. Default 0.')
    parser.add_argument('--workers', type=int, default=12)
    parser.add_argument('--input', type=Path, default=NO_FILE)
    args = parser.parse_args()

    try:
        items = json.loads(args.input.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as error:
        print(f'Could not read {args.input}: {error}', file=sys.stderr)
        return 0
    if not isinstance(items, list):
        print('Input is not a shop list. Cache left unchanged.', file=sys.stderr)
        return 0

    websites = _websites(items)
    cache = checks.load_cache()
    before = {
        key: (entry.get('verdict'), entry.get('reason'))
        for key, entry in (cache.get('results') or {}).items()
    }
    try:
        checks.refresh_cache(
            websites,
            cache=cache,
            seconds=max(0, args.seconds),
            max_age_days=args.max_age_days,
            workers=max(1, args.workers),
        )
        checks.save_cache(cache)
    except Exception as error:
        print(f'Website check stopped early: {error}', file=sys.stderr)
        return 0

    dead_rows = checks.dead_shop_rows(items, cache)
    unique = {checks.cache_key(url) for url in websites if checks.cache_key(url)}
    cached = cache.get('results') or {}
    checked = sum(1 for key in unique if key in cached)
    print(f'Websites on Norway rows: {len(websites)}')
    print(f'Unique websites: {len(unique)}')
    print(f'Unique websites with a cache entry: {checked}')
    print(f'Shops whose website is dead in the cache: {len(dead_rows)}')
    changed = 0
    for key, entry in cached.items():
        current = (entry.get('verdict'), entry.get('reason'))
        if before.get(key) != current:
            changed += 1
    print(f'Cache rows new or changed: {changed}')
    for row in dead_rows:
        print(f"- {row['name']} ({row['municipality']}): {row['website']} [{row['reason']}]")
    return 0


if __name__ == '__main__':
    sys.exit(main())
