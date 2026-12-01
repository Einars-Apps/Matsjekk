import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mat_sjekk/widgets.dart';

import 'helpers.dart';

/// AppGallery rejected 1.1.12 (rule 3.1) because the shopping list offered an
/// ad-free purchase that said "unavailable". The Huawei flavor shows no ads,
/// so it passes onRemoveAds: null and the list must show no purchase entry.
Widget _overlay({VoidCallback? onRemoveAds, bool premiumActive = false}) {
  return MaterialApp(
    home: Scaffold(
      body: HandlelisteOverlay(
        listeNavn: 'Test',
        isFullScreen: true,
        onClose: () {},
        onToggleFullScreen: () {},
        onRename: (_, __) {},
        onShowSearch: () {},
        premiumActive: premiumActive,
        onRemoveAds: onRemoveAds,
      ),
    ),
  );
}

void main() {
  setUp(setUpHiveForTest);
  tearDown(tearDownHiveForTest);

  testWidgets('no remove-ads button or info bar without a purchase callback',
      (tester) async {
    await tester.pumpWidget(_overlay(onRemoveAds: null));
    await tester.pump();
    expect(find.byIcon(Icons.block), findsNothing);
    expect(find.text('Remove ads for more space in the shopping list'),
        findsNothing);
    expect(find.byIcon(Icons.lightbulb_outline), findsNothing);
  });

  testWidgets('Play/iOS keep the remove-ads button and info bar',
      (tester) async {
    var taps = 0;
    await tester.pumpWidget(_overlay(onRemoveAds: () => taps++));
    await tester.pump();
    expect(find.byIcon(Icons.block), findsOneWidget);
    expect(find.byIcon(Icons.lightbulb_outline), findsOneWidget);
    await tester.tap(find.byIcon(Icons.block));
    expect(taps, 1);
  });

  test('main.dart gates every PremiumScreen entry on adFreePurchaseOffered',
      () {
    final src = File('lib/main.dart').readAsStringSync();
    final screens = 'builder: (_) => PremiumScreen('.allMatches(src).length;
    expect(screens, 2, reason: 'update this guard if entry points change');
    expect(src, matches(RegExp(r'if \(adFreePurchaseOffered\)\s+ListTile\(')));
    expect(src, contains('onRemoveAds: adFreePurchaseOffered'));
  });
}
