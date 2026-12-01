import 'package:flutter/services.dart';

/// AdMob is used on Play and iOS. The Huawei AppGallery flavor never
/// initializes MobileAds, never loads ads, and never shows ad slots.
///
/// [appFlavor] is set by Flutter at compile time from `--flavor`.
bool adsEnabledFor({String? flavor}) => (flavor ?? appFlavor) != 'huawei';

/// Whether this build may initialize or show AdMob.
bool get adsEnabled => adsEnabledFor();

/// The lifetime "remove ads" purchase only makes sense where ads can appear.
/// The Huawei AppGallery flavor shows no ads, so it offers no ad-free
/// purchase, no restore and no purchase screen at all (AppGallery 3.1).
bool adFreePurchaseOfferedFor({String? flavor}) =>
    adsEnabledFor(flavor: flavor);

/// Whether this build shows any ad-free purchase entry point.
bool get adFreePurchaseOffered => adFreePurchaseOfferedFor();
