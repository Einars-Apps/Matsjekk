# Changelog

## 1.1.13

- Versjon 1.1.13+3627020. Byggnummeret ligger over alle tidligere brukte numre: iOS/TestFlight 3627010, Huawei AppGallery 3626751 og gjeldende pubspec 3626702.
- iOS deklarerer alle språk appen faktisk støtter (en, nb, sv, da, fi, de, nl, fr, it, es, pt), slik at App Store kan vise de reelle språkene i stedet for bare engelsk.
- Synlig appnavn er «Matsjekk» på iOS (hjemskjerm) og Android (launcher). Bundle-id og pakkenavn er uendret.

## Unreleased (working)

- Local Play candidate 1.1.9+3501949. 3501948 is the current internal release and is not reused. The purchase screen states whether the buy button is hidden because the local lifetime right exists, Play is unavailable, or Play did not return the product. Not uploaded.
- Android shows the existing restore control and, when the local ad-free flag is not already set, asks the store once for owned purchases after the purchase stream is subscribed. Store errors, an empty catalog, and an empty restore do not clear `adsRemoved`.
- Main CI publishes GitHub Pages only for a push to `main`. Pull requests still run analyze and test.
- A release Android bundle is not debug-signed when the upload key is missing.
- About shows the installed versionName and versionCode. The remove-ads screen stays in the menu and shopping-list bar after a purchase.
- Android: move the supported purchase plugin to `in_app_purchase` 3.3.x so the resolved Google Play Billing Library is 9.1.0 (was 7.1.1). The lifetime remove-ads product id is unchanged. Gradle 8.14.3, Android Gradle Plugin 8.13.1 and Kotlin 2.3.20 are the minimum current Flutter stable accepts for that artifact without moving to Android Gradle Plugin 9.
- Set TINE and TINE dairy brands (Jarlsberg, Norvegia and the other Norwegian sub-brands) to yellow for Bovaer. TINE oppgir at de ikke lenger leverer Bovaer-melk til forbruker, men eldre produkter (f.eks. ost) kan fortsatt finnes i butikk.
- Replace the NGT-only co-occurrence monitor with a Monday OpenAI evidence review
  covering Bovaer, GMO feed, insect protein and NGT, with explicit country/level
  coverage and draft proposals requiring human approval.
- Publish the existing country rules at the app's previously missing remote
  endpoint; support additional remote categories and intentional empty overrides.
- Add safe UI helpers to avoid use_build_context_synchronously issues (`lib/ui_safe.dart`).
- Add `buildProductsIndex` helper for canonical product indexing and merging.
- Migrate `ProductInfoDialogContent` to StatefulWidget and inline alert->report flow (persisted to Hive `alerts_feedback`).
- Centralized safe dialog/snack/pop helpers and replaced unsafe calls.
- Added and stabilized widget tests for alert->report and product info dialog.
- Replaced deprecated `withOpacity` usages and migrated `RadioListTile` usages to `ListTile` selectable rows.
- Ran `dart fix --apply` and `dart format .`.
- Hardened Windows test teardown to reduce PathNotFoundException race.
- Added GitHub Actions CI workflow with pub & Flutter SDK caching and matrix for `stable`/`beta` channels.

## Notes
- Remaining work: extract rule engine to `lib/rules/`, centralize index builder, more unit tests for indexing/rules, and minor analyzer info cleanups.
