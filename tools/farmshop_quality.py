"""Cross-source matching, text repair and closure handling for farm shops.

Norway is collected from manual seeds, Hanen, Lokalmat and OpenStreetMap.
Those feeds often describe the same shop. Matching is conservative: the
normalized name must agree, and the shops must be near each other or share
a specific address, phone or website. Farms with similar names that sit
kilometres apart stay separate.

Source priority for conflicting text is seed, then Hanen, then Lokalmat,
then OSM. Hanen coordinates are the exception: the feed has swapped and
placeholder positions, so a usable Lokalmat or OSM coordinate wins.
"""
import html
import math
import os
import re
from urllib.parse import urlparse

import requests

# Name + distance. Address, phone and website may extend this, but never past
# the hard cap. Two farms a few kilometres apart are left alone.
MERGE_CLOSE_METRES = 300
MERGE_MAX_METRES = 2000
# Same farm spelled differently (Gård / Ysteri / Gardsmat) within a short walk.
MERGE_NAME_VARIANT_METRES = 150

# æ/ø/å fold to e/o/a so "Kjærland" and the OSM spelling "Kjerland" agree.
_FOLD = str.maketrans({
    'æ': 'e', 'ø': 'o', 'å': 'a',
    'Æ': 'e', 'Ø': 'o', 'Å': 'a',
})
_NAME_SUFFIXES = {
    'as', 'asa', 'gardsbutikk', 'gardsutsalg', 'gardsutsal', 'gardbutikk', 'gard', 'gaard',
}
# Bytes 0x80-0x9F decoded as Windows-1252 become punctuation such as ellipsis,
# not Latin-1 controls. "GÃ…RD" in the file is often G + Ã + U+2026.
_CP1252_MARKS = (
    '\u20ac\u201a\u0192\u201e\u2026\u2020\u2021\u02c6\u2030\u0160\u2039\u0152'
    '\u017d\u2018\u2019\u201c\u201d\u2013\u2014\u02dc\u2122\u0161\u203a\u0153\u017e\u0178'
)
_MOJIBAKE = re.compile(
    r'(?:Ã|Â)(?:[\u0080-\u00ff]|[' + _CP1252_MARKS + r'])|â€.|ï¿½'
)
_CONTROL = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]')
_GENERIC_HOSTS = {
    'facebook.com', 'fb.com', 'instagram.com', 'google.com', 'google.no',
    'goo.gl', 'maps.google.com', 'linktr.ee', 'youtube.com', 'youtu.be',
    'shops1000.com', 'lokalmat.no', 'hanen.no', 'openstreetmap.org',
    'twitter.com', 'x.com', 'tiktok.com',
}
_TEXT_FIELDS = ('name', 'address', 'description', 'municipality', 'region', 'website')
_SOURCE_PRIORITY = {'seed': 0, 'hanen': 1, 'lokalmat': 2, 'osm': 3, 'other': 4}
# Hanen pins are less trustworthy than Lokalmat and OSM when both exist.
_COORD_PRIORITY = {'seed': 0, 'lokalmat': 1, 'osm': 2, 'hanen': 3, 'other': 4}
_CLOSED_STATUS = {'closed', 'inactive', 'rejected', 'archived', 'deleted', 'permanently_closed'}

# Lokalmat repeats this exact Bygdøy point (Oslo) on producers that belong elsewhere.
# It is not a location. Treat it like 0,0: geocode a street address, or drop the pin.
LOKALMAT_DEFAULT_LAT = 59.8939224
LOKALMAT_DEFAULT_LON = 10.7149058

# Same farm, but the names or the gap are too loose for the distance rule.
# The nightly merge keeps one pin. Preferred ids are the record to keep.
NORWAY_CONFIRMED_SAME_FARM = (
    {'hanen_4380', 'hanen_2946'},  # Husøy gård / JOHAN ODDEN, Atndalsvegen 88
    {'lokalmat_11047', 'hanen_3760'},  # Den Sorte Gryte, Vågehamn / Vestbygdvegen 1030
    {'lokalmat_10907', 'hanen_4457'},  # Vang Gård, nordrevang.no, Totenvegen 1293
    {'7858461085', 'lokalmat_11027'},  # Egge Gård, Baneveien 16, Lier
    {'hanen_4385', 'lokalmat_11795'},  # Eplet Bed & Apple / Eplet, Solvorn
    {'hanen_4385', '14175883125'},  # Eplet Bed & Apple / OSM operator=Eplet
    {'lokalmat_11795', '14175883125'},  # Eplet Lokalmat / OSM, Haugen 15A
    {'lokalmat_12216', 'lokalmat_11274'},  # Brødrene Freberg DA / Hvasser asparges, Tenvikveien 11
)
# Locked Asker/Voss seed + allowlist rows. Same yard, but both pins stay.
NORWAY_DO_NOT_MERGE = (
    {'manual_asker_eplegarden_as', 'hanen_4125'},
    {'manual_smalahovetunet_voss', 'hanen_3406'},
)
# Wins the published id and coordinates when these records are merged.
NORWAY_PREFERRED_MEMBER_IDS = {
    'hanen_4201',  # Kronen Landhandleri, not the retired Kronen Agri listing
    'hanen_4380',  # Husøy gård, not JOHAN ODDEN
    'hanen_3760',  # Den Sorte Gryte at Vågehamn, beside Vestbygdvegen 1030
    '9651279469',  # Lunde Gardsmat AS; the other OSM node is the same phone
    'lokalmat_11397',  # Jåttå Gårdsbryggeri already pinned in Stavanger
    '7858461085',  # Egge Gård OSM shop=farm; lokalmat_11027 stays as a source
    'hanen_4385',  # Eplet Bed & Apple, not the OSM or Lokalmat spelling
    'lokalmat_12216',  # Brødrene Freberg DA, not the Hvasser asparges listing
}

# Gardvegen 30, 6450 Hjelset. Kartverket representasjonspunkt, checked 2026-12-04.
# https://ws.geonorge.no/adresser/v1/sok?sok=Gardvegen%2030%2C%20Hjelset
# The Lokalmat API coordinate (61.121, 10.453) is not this address. OSM node
# 14111616645 sits on the Kartverket point, and https://reinagard.no/ describes
# the gårdsutsalg at Hjelset.
# Baneveien 16, 3405 Lier. Kartverket representasjonspunkt, checked 2026-12-28.
# https://ws.geonorge.no/adresser/v1/sok?sok=Baneveien%2016%2C%20Lier
# Haugen 15A, 6879 Solvorn. Kartverket representasjonspunkt, checked 2026-12-28.
# https://ws.geonorge.no/adresser/v1/sok?sok=Haugen%2015A%2C%20Solvorn
# Lokalmat pins for both shops are rounded, and the Eplet Lokalmat pin is more
# than 2 km from the OSM node, so the nightly merge needs the Kartverket point
# before the confirmed-same-farm rule can join them.
_EGGE_LIER_POINT = {'lat': 59.815023, 'lon': 10.221217}
_EPLET_SOLVORN_POINT = {'lat': 61.301800, 'lon': 7.243652}
# Ænsmoen 64, 5710 Skulestadmo. Kartverket representasjonspunkt, checked 2026-12-28.
# https://ws.geonorge.no/adresser/v1/sok?sok=%C3%86nsmoen%2064%2C%20Skulestadmo
# The previous pin was Vikjavegen 356, about 9 km away, so the nightly same-id
# merge would otherwise keep both the old and the new Een gard rows.
_EEN_GARD_POINT = {'lat': 60.66840, 'lon': 6.44081}
NORWAY_COORDINATE_OVERRIDES = {
    'lokalmat_11863': {'lat': 62.7806277872117, 'lon': 7.489477617897127},
    '14093764801': {'lat': 59.615906, 'lon': 10.467964},
    'manual_asker_johnys_pies': {'lat': 59.615906, 'lon': 10.467964},
    '7858461085': _EGGE_LIER_POINT,
    'lokalmat_11027': _EGGE_LIER_POINT,
    'hanen_4385': _EPLET_SOLVORN_POINT,
    'lokalmat_11795': _EPLET_SOLVORN_POINT,
    '14175883125': _EPLET_SOLVORN_POINT,
    'manual_een_gard_voss': _EEN_GARD_POINT,
}

# Owner-approved address and website. Applied by source id before the merge
# and again on the published pin, so Hanen's "Eplet" address and a blank OSM
# website cannot win on the next nightly run.
NORWAY_RECORD_OVERRIDES = {
    '7858461085': {
        'address': 'Baneveien 16, 3405 Lier',
        'website': 'https://egge.as/',
        'lat': 59.815023,
        'lon': 10.221217,
    },
    'hanen_4385': {
        'address': 'Haugen 15A, 6879 Solvorn',
        'lat': 61.301800,
        'lon': 7.243652,
    },
    'manual_een_gard_voss': {
        'address': 'Ænsmoen 64, 5710 Skulestadmo',
        'lat': 60.66840,
        'lon': 6.44081,
        'source': 'https://eengard.no',
    },
    'manual_voss_gardsmat': {
        'source': 'https://www.visitvoss.no/voss-gardsmat-ullestadteigen',
    },
}

# Confirmed not farm shops, or not open. The nightly fetch would otherwise
# import them again. Each id is cited in the pull request.
NORWAY_EXCLUDED_SOURCE_IDS = {
    '14101855902',  # Littbonde nettbutikk, https://littbonde.no/
    '14197280386',  # Matauk, town shop in Voss, https://mataukvoss.no/
    '14188647100',  # Grevskapet mosteri is not built yet, https://grevskapet.no/
    'lokalmat_12010',  # Bakeriet AS
    'lokalmat_12494',  # Kaffeakademiet
    'lokalmat_10764',  # Fjåk sjokolade, Kvednavegen 4, Eidfjord, permanently closed
    '1852898210',  # Sand Gård, Storengene, Holmsbu (Asker). OSM node is still active.
    'manual_asker_sand_gard',  # same Sand Gård, manual Asker seed about 100 m from the OSM node
    # Ordinary grocery-like OSM nodes, not farm shops. Matched by OSM id only.
    # Åsvang Gård (hanen_971) is not in this set.
    '1215970477',  # Nordbygata dagligvare
    '3650497113',  # All In One
    '2110528993',  # Sagene Torg
    '113600276',  # Sagene Frukt & Grønt
    '111470417',  # Torvet
    'lokalmat_12514',  # Cookieverket, home bakery in Os
    'lokalmat_12520',  # J2 Kimchi, urban producer in Oslo
    'lokalmat_11930',  # Kjøkkensjefen AS, catering in Tromsø
    'lokalmat_12281',  # Veiholmen Handel, Smøla, not a farm shop
    '14203397831',  # Vingarden på Jølst, no gårdsutsalg
    '14174901821',  # Unas mat av kjærlighet, Moss/Rygge, not a farm shop
    'lokalmat_11275',  # Tya Bryggeri, deleted from Brønnøysund 2026-06-03
    'lokalmat_11142',  # Lillehammer Bryggeri AS, winding-up from 2026-10-31
}

# Non-Norway OSM ids removed in the Saturday review. The nightly Overpass query
# also imports produce=* land, marketplaces and ordinary shops, so these ids
# must stay out after the next fetch. Norway keeps its own list above.
OTHER_EXCLUDED_SOURCE_IDS = {
    # Sweden: marketplaces, ordinary shops, vacant premises, forest and fields.
    '567173646', '772330136', '1225220862', '1309301894', '2134039038', '2575428495',
    '3535732883', '3786516975', '6601397497', '6772719784', '7395545932', '9831727588',
    '10264952022', '11123450744', '10934151895', '11178472475', '11473034510',
    '11336774763', '11635683661', '12320276874', '13038863685', '13157714441',
    '28901326', '41530300', '38097893', '45133521', '54621738', '88426613',
    '67384602', '143055497', '179088313', '187072516', '225410338', '218247542',
    '225410597', '232775324', '298566329', '469234461', '674628430', '709157629',
    '754371092', '760073438', '760073439', '1250224431', '1300076041', '1347059664',
    '7368978', '10608879',
    '756635651', '1332646377', '1326129924', '1332646396', '1332654778', '1332654783',
    '1372886768', '1570367012', '1574975249', '1594535405', '1619210728', '1670453051',
    '1726889282', '1780649115', '1831920377', '1844283629', '1897902192', '1958044242',
    '2139231460', '2829498054', '3687284617', '3882917041', '4356741063', '4496973301',
    '5105103624', '5825546362', '6302316116', '7095901985', '7150700529', '9938974317',
    '10677016900', '10814492692', '11092816685', '12006173224', '12009135367',
    '12134311784', '12162284158', '12666718675', '12500950910', '13108581001',
    '13254034305', '13403420488', '115040342', '195620147', '842731692', '893069820',
    '1196379716', '1252493286', '16315909', '5051953096',
    '11067162602', '13119429316', '200077937',
    '1632019570', '1239298270', '1346751910', '2521336638', '3790713919', '3390634057',
    '4353770385', '5893750102', '8607671320', '8996248417', '9039843932', '10008809779',
    '10781585459', '11091323205', '11544141630', '12025517655', '12674338016',
    '12896340478', '12748351423', '223061205', '1035041594', '1300101906', '1300101900',
    '4359591109', '7036061525', '7624970537', '9018095817', '12027839557',
    '82981239', '734492266', '734492269', '735127148', '418253051', '481820305',
    '520133380', '491761988', '520133385', '631864435', '631865283', '660540369',
    '667111156', '697842075', '734435990', '697842076', '735127149', '734492270',
    '791161752', '842135997', '906843124', '906843123', '906843125', '906843126',
    '944020865', '944114381', '1161326968', '1215473814', '1238607335', '1306000282',
    '1264769134', '1307217691', '1313790186', '1313790187', '1343816462', '1386609789',
    '11281210', '15616563', '12074553', '5500342',
    # Same farm published twice.
    '1092678702',  # Lakene Ostgård, duplicate of way 1305230729
    '6804075215',  # Muddus hjortron cafe pin, same website as 4382594814
    '5096457552',  # Smultronboda, duplicate of 2626324397
    '6617522891',  # Ägg, duplicate of 6617522890
    # United Kingdom wine and cheese merchants imported as farm shops.
    '695694741',
    '761293929',
    '1287703218',
    '1578762328',
    '1770023215',
    '1945540083',
    '2445212617',
    '2445274147',
    '2445286882',
    '2608677671',
    '2760433947',
    '2964371515',
    '3023216892',
    '3522446401',
    '3595312243',
    '3874851605',
    '4014638638',
    '4038588664',
    '4077376156',
    '4230031380',
    '4656373400',
    '4831380176',
    '5043285519',
    '5181111869',
    '5181261552',
    '6816153209',
    '7176852702',
    '7201417691',
    '7243183728',
    '7433744061',
    '8041975874',
    '11343688879',
    '11528412880',
    '11573783232',
    '11787388957',
    '12380970275',
    '12395959289',
    '12842010144',
    '13198575938',
    '13340855712',
    '13391748096',
    '13617110788',
    '149780185',
    '159741210',
    '303825731',
    '348561725',
    '380200997',
    '453082809',
    '492193403',
    '533458457',
    '545052426',
    '547497220',
    '616144906',
    '690306971',
    '1137051755',
    '1173822063',
    '1348086001',
}

# Shops checked against a primary source and, where they have a street
# address, against Kartverket. OSM and Hanen ids are reused so the nightly
# fetch merges with the live record instead of inserting a second row.
VERIFIED_NEW_SHOPS = [
    {
        'id': 14093764801,
        'name': "Johny's Pies",
        'country': 'Norway',
        'region': 'Akershus',
        'municipality': 'Asker',
        'products': ['Paier'],
        'website': 'https://johnyspies.no/',
        'lat': 59.615906,
        'lon': 10.467964,
        'address': 'Nordjordet 2, 3490 Klokkarstua',
        'openingHours': '06–24 hver dag',
        'source': 'https://johnyspies.no/',
    },
    {
        'id': 14070744101,
        'name': 'Egeland Familiegård',
        'country': 'Norway',
        'region': None,
        'municipality': 'Kvinesdal',
        'products': [],
        'website': 'https://norskegarder.no/egeland-familiegard',
        'lat': 58.3017381,
        'lon': 6.9477527,
        'address': 'Egelandsletta 23',
        'phone': '+47 992 77 923',
        'source': 'https://www.openstreetmap.org/node/14070744101',
    },
    {
        'id': 14019555980,
        'name': 'Grimset Gård',
        'country': 'Norway',
        'region': None,
        'municipality': 'Løten',
        'products': [],
        'website': 'https://www.grimset.no/',
        'lat': 60.7986593,
        'lon': 11.262329,
        'address': 'Kongsvegen 736',
        'source': 'https://www.openstreetmap.org/node/14019555980',
    },
    {
        'id': 14082016270,
        'name': 'Gårdsbutikk Fokhol',
        'country': 'Norway',
        'region': None,
        'municipality': 'Stange',
        'products': [],
        'website': None,
        'lat': 60.7230497,
        'lon': 11.1544065,
        'address': 'Fokholgutua 216',
        'openingHours': 'Mo-Su 09:00-20:00',
        'source': 'https://www.openstreetmap.org/node/14082016270',
    },
    {
        'id': 14084416353,
        'name': 'Ilåven',
        'country': 'Norway',
        'region': None,
        'municipality': 'Kongsberg',
        'products': [],
        'website': None,
        'lat': 59.6067144,
        'lon': 9.7298449,
        'address': 'Landeveien 6',
        'phone': '+47 902 24 904',
        'openingHours': 'Th 12:00-17:00; Fr 12:00-18:00; Sa 15:00-18:00',
        'source': 'https://www.openstreetmap.org/node/14084416353',
    },
    {
        'id': 1546906289,
        'name': 'Kristins Gårdsutsalg',
        'country': 'Norway',
        'region': None,
        'municipality': None,
        'products': [],
        'website': None,
        'lat': 58.1675523,
        'lon': 7.5564809,
        'address': None,
        'source': 'https://www.openstreetmap.org/way/1546906289',
    },
    {
        'id': 1546906296,
        'name': 'Kristins Gårdsutsalg',
        'country': 'Norway',
        'region': None,
        'municipality': None,
        'products': [],
        'website': None,
        'lat': 58.1674687,
        'lon': 7.5562136,
        'address': None,
        'source': 'https://www.openstreetmap.org/way/1546906296',
    },
    {
        'id': 6341734271,
        'name': 'Ullandhaug gårdsbutikk',
        'country': 'Norway',
        'region': 'Rogaland',
        'municipality': 'Stavanger',
        'products': [],
        'website': 'https://www.ullandhauggardsbutikk.no/',
        'lat': 58.9712684,
        'lon': 5.7391782,
        'address': 'Verksgata 13',
        'phone': '+47 908 13 588',
        'openingHours': 'Mo-Fr 10:00-18:00, Sa 10:00-17:00',
        'source': 'https://www.openstreetmap.org/node/6341734271',
    },
    {
        'id': 'manual_ullandhaug_gardsbutikk_ullandhaugveien',
        'name': 'Ullandhaug gårdsbutikk',
        'country': 'Norway',
        'region': 'Rogaland',
        'municipality': 'Stavanger',
        'products': [],
        'website': 'https://www.ullandhauggardsbutikk.no/',
        'lat': 58.94217,
        'lon': 5.70035,
        'address': 'Ullandhaugveien 150',
        'phone': '+47 908 18 036',
        'openingHours': 'Mo-Fr 10:00-17:00; Sa 10:00-16:00',
        'source': 'https://www.ullandhauggardsbutikk.no/',
    },
    {
        'id': 6346766473,
        'name': 'Gardsbutikken & gartneriet',
        'country': 'Norway',
        'region': None,
        'municipality': 'Aurland',
        'products': [],
        'website': 'https://www.sjh.vgs.no/',
        'lat': 60.9036411,
        'lon': 7.2003773,
        'address': None,
        'source': 'https://www.openstreetmap.org/node/6346766473',
    },
    {
        'id': 14070450577,
        'name': 'Hjelmark Gård - Jordbær og ved',
        'country': 'Norway',
        'region': None,
        'municipality': None,
        'products': [],
        'website': None,
        'lat': 59.5545654,
        'lon': 11.2460586,
        'address': None,
        'source': 'https://www.openstreetmap.org/node/14070450577',
    },
    {
        'id': 'hanen_4390',
        'name': 'Spireriet',
        'country': 'Norway',
        'region': 'Vestfold',
        'municipality': 'Larvik',
        'products': [],
        'website': 'https://www.facebook.com/profile.php?id=61586120230478',
        'lat': 59.042701,
        'lon': 10.125665,
        'address': 'Østbyveien 144',
        'phone': '48118149',
        'source': 'https://www.hanen.no/bedrift/spireriet/',
    },
    {
        'id': 'hanen_4413',
        'name': 'Jåbekk Gård AS',
        'country': 'Norway',
        'region': None,
        'municipality': 'Mandal',
        'products': [],
        'website': 'https://jabekk.no',
        'lat': 58.03173587586031,
        'lon': 7.509313016854909,
        'address': 'Tregdeveien 58',
        'phone': '95188328',
        'source': 'https://www.hanen.no/bedrift/jaabekk-gaard-as/',
    },
    {
        'id': 'hanen_4457',
        'name': 'Vang Gård Gårdsutsalg',
        'country': 'Norway',
        'region': 'Oppland',
        'municipality': 'Skreia',
        'products': [],
        'website': 'https://nordrevang.no',
        'lat': 60.645889,
        'lon': 10.997833,
        'address': 'Totenvegen 1293',
        'phone': '90049069',
        'source': 'https://www.hanen.no/bedrift/vang-gaard-gaardsutsalg/',
    },
    {
        'id': 14308813035,
        'name': 'Eplehagen Havna',
        'country': 'Norway',
        'region': None,
        'municipality': 'Hvaler',
        'products': [],
        'website': 'https://www.eplehagenhavna.no',
        'lat': 59.0783873,
        'lon': 10.9018707,
        'address': 'Havna 31',
        'openingHours': 'Sa-Su 12:00-15:00',
        'source': 'https://www.openstreetmap.org/node/14308813035',
    },
    {
        'id': 14111616645,
        'name': 'Reina Fruktgård',
        'country': 'Norway',
        'region': None,
        'municipality': 'Molde',
        'products': [],
        'website': 'https://reinagard.no/',
        'lat': 62.780696,
        'lon': 7.4893525,
        'address': 'Gardvegen 30',
        'phone': '+47 971 80 405',
        'openingHours': 'Mo-Sa 10:00-18:00',
        'source': 'https://www.openstreetmap.org/node/14111616645',
    },
    {
        'id': 7858461085,
        'name': 'Egge Gård',
        'country': 'Norway',
        'region': None,
        'municipality': None,
        'products': [],
        'website': 'https://egge.as/',
        'lat': 59.815023,
        'lon': 10.221217,
        'address': 'Baneveien 16, 3405 Lier',
        'source': 'https://www.openstreetmap.org/node/7858461085',
    },
    {
        'id': 'hanen_4385',
        'name': 'Eplet Bed & Apple',
        'country': 'Norway',
        'region': 'Vestland',
        'municipality': 'Solvorn',
        'products': [],
        'website': 'https://www.eplet.no',
        'lat': 61.301800,
        'lon': 7.243652,
        'address': 'Haugen 15A, 6879 Solvorn',
        'phone': '416 49 469',
        'source': 'https://www.hanen.no/bedrift/eplet-bed-and-apple/',
    },
]

_report = {
    'merges': [],
    'unrepaired_text': [],
    'unrepaired_coordinates': [],
    'removed_closed': [],
    'closure_conflicts': [],
}
_geocode_cache = {}


def reset_report():
    for rows in _report.values():
        rows.clear()


def quality_report():
    return _report


def clean_text(value):
    """Repair text we can prove is encoding damage. Leave the rest untouched."""
    if not isinstance(value, str):
        return value
    # Mojibake repair has to run before NBSP is folded to a normal space.
    # U+00A0 is the second byte of characters such as "à" when UTF-8 was read as Latin-1.
    text = html.unescape(html.unescape(value))
    if not _has_bad_encoding(text):
        text = _normalize_whitespace(text)
        return text
    repaired = _repair_mojibake(text)
    if repaired is None:
        return text
    if _has_bad_encoding(repaired):
        return _normalize_whitespace(text)
    return _normalize_whitespace(repaired)


def _normalize_whitespace(text):
    text = text.replace('\u00a0', ' ').replace('\u00ad', '')
    text = text.replace('\u200b', '').replace('\u200c', '').replace('\u200d', '').replace('\ufeff', '')
    text = text.replace('\r\n', ' ').replace('\r', ' ').replace('\n', ' ').replace('\t', ' ')
    text = _CONTROL.sub('', text)
    text = re.sub(r'(?<=\w)`(?=\w)', "'", text)
    return re.sub(r'[ ]+', ' ', text).strip()


def clean_shop_record(item):
    if not isinstance(item, dict):
        return item
    cleaned = dict(item)
    ident = cleaned.get('id')
    for field in _TEXT_FIELDS:
        raw = cleaned.get(field)
        if not isinstance(raw, str) or not raw:
            continue
        fixed = clean_text(raw)
        if fixed != raw and _has_bad_encoding(raw) and _has_bad_encoding(fixed):
            _report['unrepaired_text'].append({'id': ident, 'field': field, 'value': raw})
            continue
        if _has_bad_encoding(fixed):
            _report['unrepaired_text'].append({'id': ident, 'field': field, 'value': raw})
            continue
        cleaned[field] = fixed
    products = cleaned.get('products')
    if isinstance(products, list):
        fixed_products = []
        for product in products:
            if not isinstance(product, str):
                fixed_products.append(product)
                continue
            fixed = clean_text(product)
            if _has_bad_encoding(fixed):
                _report['unrepaired_text'].append({'id': ident, 'field': 'products', 'value': product})
                fixed_products.append(product)
            else:
                fixed_products.append(fixed)
        cleaned['products'] = fixed_products
    return cleaned


def match_name(value):
    text = clean_text(value or '').lower().translate(_FOLD)
    text = re.sub(r'\ba\s*/\s*s\b', 'as', text)
    text = text.replace('&', ' og ')
    text = re.sub(r'[^a-z0-9]+', ' ', text)
    tokens = [token for token in text.split() if token]
    while tokens and tokens[-1] in _NAME_SUFFIXES:
        tokens.pop()
    return ' '.join(tokens)


def match_address(value):
    text = clean_text(value or '').lower().translate(_FOLD)
    if not text:
        return ''
    text = re.sub(r'\b\d{4}\b', ' ', text)
    text = re.sub(r'veien\b', 'vegen', text)
    text = re.sub(r'\bvn\b', 'vegen', text)
    text = re.sub(r'[^a-z0-9]+', ' ', text)
    tokens = [token for token in text.split() if token and token not in {'norge', 'norway'}]
    if not any(any(char.isdigit() for char in token) for token in tokens):
        return ''
    normalized = ' '.join(tokens)
    if len(normalized) < 6:
        return ''
    return normalized


def match_phone(value):
    digits = re.sub(r'\D', '', value or '')
    if digits.startswith('0047'):
        digits = digits[4:]
    elif digits.startswith('47') and len(digits) > 8:
        digits = digits[2:]
    if len(digits) < 8:
        return ''
    return digits[-8:]


def match_domain(value):
    raw = (value or '').strip()
    if not raw:
        return ''
    try:
        host = urlparse(raw if '://' in raw else f'https://{raw}').hostname or ''
    except ValueError:
        return ''
    host = host.lower()
    if host.startswith('www.'):
        host = host[4:]
    if not host or host in _GENERIC_HOSTS or any(host.endswith('.' + generic) for generic in _GENERIC_HOSTS):
        return ''
    return host


def shop_source_kind(item):
    ident = str((item or {}).get('id') or '')
    if ident.startswith('manual_'):
        return 'seed'
    if ident.startswith('hanen_'):
        return 'hanen'
    if ident.startswith('lokalmat_'):
        return 'lokalmat'
    source = ((item or {}).get('source') or '').lower()
    if 'hanen.no' in source and not ident.isdigit():
        return 'hanen'
    if 'lokalmat.no' in source and not ident.isdigit():
        return 'lokalmat'
    if ident.isdigit() or 'openstreetmap.org' in source:
        return 'osm'
    return 'other'


def osm_closure_reason(tags):
    """Return a short reason when an OSM element is permanently closed."""
    if not isinstance(tags, dict):
        return None
    for key, value in tags.items():
        lowered = str(key).lower()
        if lowered.startswith(('disused:', 'abandoned:', 'was:', 'razed:')):
            return f'OSM {key}={value}'
        if lowered in {'disused', 'abandoned', 'razed'} and str(value).strip().lower() in {'yes', 'true', '1'}:
            return f'OSM {key}={value}'
    hours = str(tags.get('opening_hours') or '').strip().lower()
    if hours in {'closed', 'off'}:
        return f'OSM opening_hours={tags.get("opening_hours")}'
    return None


def source_record_closure_reason(record, source_name):
    """Honour a closure flag when the upstream record actually has one."""
    if not isinstance(record, dict):
        return None
    status = str(record.get('status') or '').strip().lower()
    if status in _CLOSED_STATUS:
        return f'{source_name} status={record.get("status")}'
    for key in ('permanently_closed', 'is_closed', 'closed'):
        if key in record and str(record.get(key)).strip().lower() in {'1', 'true', 'yes', 'closed'}:
            return f'{source_name} {key}={record.get(key)}'
    if 'active' in record and str(record.get('active')).strip().lower() in {'0', 'false', 'no'}:
        return f'{source_name} active={record.get("active")}'
    return None


def pick_address_hit(query, hits, place_hint=None):
    """Choose one Kartverket hit when the street and house number agree."""
    streets, numbers = _parsed_address(query)
    if not numbers or not streets:
        return None
    matched = []
    for hit in hits or []:
        hit_streets, hit_numbers = _parsed_address(hit.get('adressetekst') or '')
        if hit_numbers != numbers:
            continue
        if not all(street in hit_streets for street in streets):
            continue
        matched.append(hit)
    if place_hint:
        hint = _fold(place_hint)
        hinted = [
            hit for hit in matched
            if _fold(hit.get('poststed')) == hint or _fold(hit.get('kommunenavn')) == hint
        ]
        if len(hinted) == 1:
            return hinted[0]
        if len(hinted) > 1:
            return None
    if len(matched) == 1:
        return matched[0]
    return None


def _address_search_variants(address, place_hint=None):
    """Street queries Kartverket actually indexes, including a spaced veg/vei form."""
    raw = (address or '').strip()
    if not raw:
        return []
    spaced = re.sub(
        r'(?i)(?<=[0-9A-Za-zÅÄÖÆØåäöæø])(veien|vegen|vei|veg)\b',
        r' \1',
        raw,
    )
    variants = []
    for text in (raw, spaced):
        if text and text not in variants:
            variants.append(text)
        if place_hint and text:
            hinted = f'{text}, {place_hint}'
            if hinted not in variants:
                variants.append(hinted)
    return variants


def _kartverket_search(query):
    """One address query, following a few pages so a common street is not truncated."""
    hits = []
    for page in range(3):
        response = requests.get(
            'https://ws.geonorge.no/adresser/v1/sok',
            params={'sok': query, 'fuzzy': 'false', 'treffPerSide': 100, 'side': page},
            timeout=20,
            headers={'User-Agent': 'matsjekk-farmshops/1.0'},
        )
        response.raise_for_status()
        payload = response.json()
        rows = payload.get('adresser') or []
        if not rows:
            break
        for row in rows:
            if not isinstance(row, dict):
                continue
            point = row.get('representasjonspunkt') or {}
            lat = _to_float(point.get('lat'))
            lon = _to_float(point.get('lon'))
            if lat is None or lon is None:
                continue
            hits.append({
                'adressetekst': row.get('adressetekst') or '',
                'postnummer': str(row.get('postnummer') or ''),
                'poststed': row.get('poststed') or '',
                'kommunenavn': row.get('kommunenavn') or '',
                'lat': lat,
                'lon': lon,
            })
        total = (payload.get('metadata') or {}).get('totaltAntallTreff') or 0
        if len(hits) >= total:
            break
    return hits


def kartverket_geocode(address, place_hint=None):
    """Return (lat, lon) from the official address search, or None.

    The municipality or postal place is a filter on the hits. It is also sent
    as a query variant, but a hint Kartverket does not spell (for example
    BODO) must not hide the street.
    """
    query = (address or '').strip()
    if not query or os.getenv('FARMSHOP_SKIP_GEOCODE') == '1':
        return None
    cache_key = (query.lower(), _fold(place_hint or ''))
    if cache_key in _geocode_cache:
        return _geocode_cache[cache_key]
    hits = []
    seen = set()
    any_success = False
    for variant in _address_search_variants(query, place_hint):
        try:
            found = _kartverket_search(variant)
        except (requests.RequestException, ValueError):
            continue
        any_success = True
        for hit in found:
            key = (hit['adressetekst'], hit['postnummer'], hit['lat'], hit['lon'])
            if key in seen:
                continue
            seen.add(key)
            hits.append(hit)
    if not any_success:
        _geocode_cache[cache_key] = None
        return None
    chosen = pick_address_hit(query, hits, place_hint)
    result = None if not chosen else (chosen['lat'], chosen['lon'])
    _geocode_cache[cache_key] = result
    return result


def repair_shop_coordinates(item, geocoder=None):
    """Swap reversed Norway pins and replace known bad coordinates."""
    if not isinstance(item, dict):
        return item
    repaired = dict(item)
    ident = str(repaired.get('id') or '')
    record = NORWAY_RECORD_OVERRIDES.get(ident)
    if record:
        repaired.update(record)
    override = NORWAY_COORDINATE_OVERRIDES.get(ident)
    if override:
        repaired['lat'] = override['lat']
        repaired['lon'] = override['lon']
        return repaired

    lat = _to_float(repaired.get('lat'))
    lon = _to_float(repaired.get('lon'))
    if lat is None or lon is None:
        return repaired
    if _in_norway(lon, lat) and not _in_norway(lat, lon):
        lat, lon = lon, lat
        repaired['lat'], repaired['lon'] = lat, lon
    if _is_placeholder(lat, lon):
        geocoded = _geocode_shop(repaired, geocoder)
        if geocoded:
            repaired['lat'], repaired['lon'] = geocoded
        elif geocoder is not None:
            repaired['lat'], repaired['lon'] = None, None
            _report['unrepaired_coordinates'].append({
                'id': repaired.get('id'),
                'name': repaired.get('name'),
                'reason': 'placeholder 58,7 without a Kartverket hit',
            })
        return repaired
    if _is_lokalmat_default(lat, lon) or not _in_norway(lat, lon):
        geocoded = _geocode_shop(repaired, geocoder)
        if (
            geocoded
            and _in_norway(geocoded[0], geocoded[1])
            and not _is_lokalmat_default(geocoded[0], geocoded[1])
        ):
            repaired['lat'], repaired['lon'] = geocoded
            return repaired
        reason = (
            'repeated Lokalmat coordinate without a usable Kartverket hit'
            if _is_lokalmat_default(lat, lon)
            else 'coordinates outside Norway'
        )
        _report['unrepaired_coordinates'].append({
            'id': repaired.get('id'),
            'name': repaired.get('name'),
            'address': repaired.get('address'),
            'reason': reason,
        })
        return None
    return repaired


def merge_cross_source(items):
    """Collapse records of the same shop. Distant same-name farms stay put."""
    rows = [item for item in items if isinstance(item, dict)]
    parent = list(range(len(rows)))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(left, right):
        root_left, root_right = find(left), find(right)
        if root_left != root_right:
            parent[root_right] = root_left

    edges = []
    for left in range(len(rows)):
        for right in range(left + 1, len(rows)):
            distance = _pair_distance(rows[left], rows[right])
            if _should_merge(rows[left], rows[right], distance):
                edges.append((left, right, distance))
                union(left, right)

    groups = {}
    for index in range(len(rows)):
        groups.setdefault(find(index), []).append(index)

    # A chain of loose links must not pull shops more than the hard cap apart
    # into one record. Rebuild those groups from the short links only.
    for root, indexes in list(groups.items()):
        if _span(rows, indexes) <= MERGE_MAX_METRES:
            continue
        for index in indexes:
            parent[index] = index
        for left, right, distance in edges:
            if left not in indexes or right not in indexes:
                continue
            if distance is not None and distance <= MERGE_CLOSE_METRES:
                union(left, right)
            elif str(rows[left].get('id')) == str(rows[right].get('id')) and distance is not None and distance <= MERGE_MAX_METRES:
                union(left, right)
        for index in indexes:
            groups.setdefault(find(index), [])
        rebuilt = {}
        for index in indexes:
            rebuilt.setdefault(find(index), []).append(index)
        del groups[root]
        groups.update(rebuilt)

    merged = []
    seen = set()
    for index in range(len(rows)):
        root = find(index)
        if root in seen:
            continue
        seen.add(root)
        members = [rows[member] for member in groups.get(root, [index])]
        combined = _combine_members(members)
        if combined is not None:
            merged.append(combined)
    return merged


def prepare_norway_items(items, geocoder=None):
    """Clean, repair coordinates and merge one Norway collection."""
    prepared = []
    for item in list(items) + list(VERIFIED_NEW_SHOPS):
        if not isinstance(item, dict) or is_excluded_source(item):
            continue
        repaired = repair_shop_coordinates(clean_shop_record(dict(item)), geocoder=geocoder)
        if repaired is None:
            continue
        prepared.append(repaired)
    return apply_norway_record_overrides(merge_cross_source(prepared))


def apply_norway_record_overrides(items):
    """Keep owner-approved address, website and Kartverket point on the published pin."""
    adjusted = []
    for item in items:
        if not isinstance(item, dict):
            adjusted.append(item)
            continue
        override = NORWAY_RECORD_OVERRIDES.get(str(item.get('id') or ''))
        if override is None:
            for source in item.get('sources') or []:
                if isinstance(source, dict):
                    override = NORWAY_RECORD_OVERRIDES.get(str(source.get('id') or ''))
                    if override:
                        break
        if not override:
            adjusted.append(item)
            continue
        updated = dict(item)
        updated.update(override)
        adjusted.append(updated)
    return adjusted


def is_excluded_source(item):
    if not isinstance(item, dict):
        return False
    if str(item.get('id') or '') in NORWAY_EXCLUDED_SOURCE_IDS:
        return True
    for source in item.get('sources') or []:
        if isinstance(source, dict) and str(source.get('id') or '') in NORWAY_EXCLUDED_SOURCE_IDS:
            return True
    return False


def is_excluded_other_source(item):
    """Drop reviewed non-Norway OSM ids. Norway uses is_excluded_source only."""
    if not isinstance(item, dict):
        return False
    if str(item.get('id') or '') in OTHER_EXCLUDED_SOURCE_IDS:
        return True
    for source in item.get('sources') or []:
        if isinstance(source, dict) and str(source.get('id') or '') in OTHER_EXCLUDED_SOURCE_IDS:
            return True
    return False


def _combine_members(members):
    active = []
    closed = []
    for member in members:
        reason = member.get('closure_reason') if member.get('permanently_closed') else None
        if reason:
            closed.append(member)
        else:
            active.append(member)
    if closed and not active:
        kept = _preferred_member(closed)
        _report['removed_closed'].append({
            'id': kept.get('id'),
            'name': kept.get('name'),
            'reason': kept.get('closure_reason'),
            'ids': [member.get('id') for member in closed],
        })
        return None
    if closed and active:
        kept = _preferred_member(active)
        _report['closure_conflicts'].append({
            'id': kept.get('id'),
            'name': kept.get('name'),
            'closed_reasons': [member.get('closure_reason') for member in closed],
            'active_ids': [member.get('id') for member in active],
        })
        members = active

    ordered = sorted(enumerate(members), key=lambda pair: (
        0 if str(pair[1].get('id')) in NORWAY_PREFERRED_MEMBER_IDS else 1,
        _SOURCE_PRIORITY.get(shop_source_kind(pair[1]), 9),
        0 if pair[1].get('address') else 1,
        pair[0],
    ))
    base = dict(ordered[0][1])
    for _, member in ordered[1:]:
        for field in ('name', 'region', 'municipality', 'address', 'website', 'source', 'phone', 'openingHours', 'description'):
            if _blank(base.get(field)) and not _blank(member.get(field)):
                base[field] = member.get(field)
        if _is_directory_website(base.get('website')) and not _is_directory_website(member.get('website')) and member.get('website'):
            base['website'] = member.get('website')
    products = []
    for member in [item for _, item in ordered]:
        for product in member.get('products') or []:
            if product and product not in products:
                products.append(product)
    base['products'] = products
    coordinates = _best_coordinates([item for _, item in ordered])
    if coordinates:
        base['lat'], base['lon'] = coordinates
    sources = _source_list(members)
    if len(members) > 1:
        base['sources'] = sources
        distance = _span_members(members)
        _report['merges'].append({
            'id': base.get('id'),
            'name': base.get('name'),
            'merged_ids': [member.get('id') for member in members],
            'distance_m': None if distance is None else round(distance),
        })
    base.pop('permanently_closed', None)
    base.pop('closure_reason', None)
    return base


def _source_list(members):
    rows = []
    seen = set()
    ordered = sorted(members, key=lambda item: _SOURCE_PRIORITY.get(shop_source_kind(item), 9))
    for member in ordered:
        for entry in member.get('sources') or []:
            if not isinstance(entry, dict):
                continue
            # Directory lines reuse the shop id with another kind. Keying on id
            # alone would drop Rett fra Bonden / Tuni / Gårdstur when the seed
            # is merged with itself on the next nightly run.
            key = (str(entry.get('id')), str(entry.get('kind') or ''))
            if key in seen:
                continue
            seen.add(key)
            rows.append({key_name: entry.get(key_name) for key_name in ('id', 'kind', 'url') if entry.get(key_name) not in (None, '')})
        ident = member.get('id')
        key = (str(ident), shop_source_kind(member))
        if key in seen:
            continue
        seen.add(key)
        row = {'id': ident, 'kind': shop_source_kind(member)}
        if member.get('source'):
            row['url'] = member.get('source')
        rows.append(row)
    return rows


def _record_ids(item):
    found = set()
    ident = item.get('id')
    if ident not in (None, ''):
        found.add(str(ident))
    for source in item.get('sources') or []:
        if isinstance(source, dict) and source.get('id') not in (None, ''):
            found.add(str(source.get('id')))
    return found


def _matches_id_pair(left, right, pairs):
    left_ids = _record_ids(left)
    right_ids = _record_ids(right)
    for pair in pairs:
        if not (left_ids & pair and right_ids & pair):
            continue
        if pair <= left_ids or pair <= right_ids:
            continue
        return True
    return False


def _farm_core_tokens(value):
    """Farm name with gaard/gård folded and the usual company suffixes removed."""
    text = clean_text(value or '').lower().translate(_FOLD)
    text = text.replace('gaard', 'gard')
    text = text.replace('&', ' og ')
    text = re.sub(r'[^a-z0-9]+', ' ', text)
    tokens = [token for token in text.split() if token]
    while tokens and tokens[-1] in _NAME_SUFFIXES:
        tokens.pop()
    return tokens


def _cores_compatible(left_name, right_name):
    left = _farm_core_tokens(left_name)
    right = _farm_core_tokens(right_name)
    if not left or not right:
        return False
    if left == right:
        return len(' '.join(left)) >= 5
    short, long = (left, right) if len(left) <= len(right) else (right, left)
    if not all(token in long for token in short):
        return False
    if len(' '.join(short)) >= 6:
        return True
    return len(short) == 1 and len(short[0]) >= 5


def _should_merge(left, right, distance):
    if distance is not None and distance > MERGE_MAX_METRES:
        return False
    if _matches_id_pair(left, right, NORWAY_DO_NOT_MERGE):
        return False
    if _matches_id_pair(left, right, NORWAY_CONFIRMED_SAME_FARM):
        return True
    close_variant = (
        distance is not None
        and distance <= MERGE_NAME_VARIANT_METRES
        and _places_compatible(left, right)
        and _cores_compatible(left.get('name'), right.get('name'))
    )
    if close_variant:
        return True
    if (
        distance is not None
        and distance <= MERGE_NAME_VARIANT_METRES
        and _places_compatible(left, right)
        and _same_address(left, right)
        and match_domain(left.get('website'))
        and match_domain(left.get('website')) == match_domain(right.get('website'))
    ):
        return True
    same_id = str(left.get('id')) == str(right.get('id')) and str(left.get('id')) not in {'', 'None'}
    if same_id and distance is not None and distance <= MERGE_MAX_METRES:
        return True
    left_name = match_name(left.get('name'))
    right_name = match_name(right.get('name'))
    if not left_name or not right_name:
        return False
    names_equal = left_name == right_name
    subset = _name_subset(left_name, right_name)
    if not names_equal and not subset:
        return False
    if distance is not None and distance <= MERGE_CLOSE_METRES and names_equal:
        return True
    if distance is not None and distance <= MERGE_CLOSE_METRES and subset and _same_address(left, right):
        return True
    if not names_equal:
        return False
    if distance is not None and distance > MERGE_CLOSE_METRES and not _places_compatible(left, right):
        return False
    close_enough = distance is None or distance <= MERGE_MAX_METRES
    if not close_enough:
        return False
    if _same_address(left, right) and (distance is not None or _same_place_name(left, right)):
        return True
    if match_phone(left.get('phone')) and match_phone(left.get('phone')) == match_phone(right.get('phone')):
        if distance is not None or _same_place_name(left, right):
            return True
    if match_domain(left.get('website')) and match_domain(left.get('website')) == match_domain(right.get('website')):
        if distance is not None or _same_place_name(left, right):
            return True
    return False


def _name_subset(left, right):
    left_tokens = left.split()
    right_tokens = right.split()
    if not left_tokens or not right_tokens or left_tokens == right_tokens:
        return False
    short, long = (left_tokens, right_tokens) if len(left_tokens) <= len(right_tokens) else (right_tokens, left_tokens)
    if len(' '.join(short)) < 6:
        return False
    return all(token in long for token in short)


def _same_address(left, right):
    address = match_address(left.get('address'))
    return bool(address) and address == match_address(right.get('address'))


def _same_place_name(left, right):
    left_place = _fold(left.get('municipality'))
    right_place = _fold(right.get('municipality'))
    return bool(left_place) and left_place == right_place


def _places_compatible(left, right):
    left_place = _fold(left.get('municipality'))
    right_place = _fold(right.get('municipality'))
    if not left_place or not right_place:
        return True
    return left_place == right_place


def _pair_distance(left, right):
    left_point = _stored_point(left)
    right_point = _stored_point(right)
    if not left_point or not right_point:
        return None
    return _haversine_metres(left_point, right_point)


def _stored_point(item):
    lat = _to_float(item.get('lat'))
    lon = _to_float(item.get('lon'))
    if lat is None or lon is None:
        return None
    if (item.get('country') or '') == 'Norway' or _in_norway(lat, lon) or _in_norway(lon, lat):
        return norway_point(lat, lon)
    if lat == 0.0 or lon == 0.0:
        return None
    return (lat, lon)


def norway_point(lat, lon):
    if _is_placeholder(lat, lon) or _is_lokalmat_default(lat, lon):
        return None
    if _in_norway(lat, lon):
        return (lat, lon)
    if _in_norway(lon, lat):
        return (lon, lat)
    return None


def _best_coordinates(members):
    preferred = [item for item in members if str(item.get('id')) in NORWAY_PREFERRED_MEMBER_IDS]
    rest = [item for item in members if str(item.get('id')) not in NORWAY_PREFERRED_MEMBER_IDS]
    ordered = preferred + sorted(rest, key=lambda item: _COORD_PRIORITY.get(shop_source_kind(item), 9))
    for item in ordered:
        point = _stored_point(item)
        if point and not _is_lokalmat_default(point[0], point[1]):
            return point
    for item in ordered:
        point = _stored_point(item)
        if point:
            return point
    return None


def _preferred_member(members):
    return sorted(members, key=lambda item: _SOURCE_PRIORITY.get(shop_source_kind(item), 9))[0]


def _span(rows, indexes):
    return _span_members([rows[index] for index in indexes])


def _span_members(members):
    points = [point for point in (_stored_point(member) for member in members) if point]
    span = 0.0
    for left in range(len(points)):
        for right in range(left + 1, len(points)):
            span = max(span, _haversine_metres(points[left], points[right]))
    return span


def _geocode_shop(item, geocoder):
    if geocoder is None:
        return None
    address = item.get('address')
    if not address or not str(address).strip():
        return None
    place = item.get('municipality') or item.get('region')
    if isinstance(place, str) and not place.strip():
        place = None
    return geocoder(address, place)


def _has_bad_encoding(value):
    return bool(_MOJIBAKE.search(value)) or '\ufffd' in value


def _repair_mojibake(value):
    current = value
    for _ in range(2):
        if not _MOJIBAKE.search(current):
            break
        nxt = _mojibake_once(current)
        if not nxt or nxt == current or len(_MOJIBAKE.findall(nxt)) >= len(_MOJIBAKE.findall(current)):
            break
        current = nxt
    if current != value and not _MOJIBAKE.search(current) and '\ufffd' not in current:
        return current
    return None


def _mojibake_once(value):
    for encoding in ('latin-1', 'cp1252'):
        try:
            candidate = value.encode(encoding).decode('utf-8')
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
        if candidate != value:
            return candidate
    return None


def _fold(value):
    return clean_text(value or '').lower().translate(_FOLD)


def _address_tokens(value):
    text = _fold(value)
    text = re.sub(r'veien\b', 'vegen', text)
    text = re.sub(r'vei\b', 'veg', text)
    text = re.sub(r'[^a-z0-9]+', ' ', text)
    tokens = [token for token in text.split() if token]
    return _split_road_suffix(tokens)


def _split_road_suffix(tokens):
    """Split Grenadersvei / Ånstadvei so they match Kartverket's spaced form."""
    split = []
    for token in tokens:
        for suffix in ('vegen', 'veg'):
            stem_length = len(token) - len(suffix)
            if token.endswith(suffix) and stem_length >= 3:
                split.append(token[:stem_length])
                split.append(suffix)
                break
        else:
            split.append(token)
    return split


def _consume_houses(tokens):
    """House numbers are digits plus an optional letter, glued or separate."""
    numbers = []
    consumed = set()
    index = 0
    while index < len(tokens):
        token = tokens[index]
        glued = re.fullmatch(r'(\d+)([a-z])', token)
        if glued:
            numbers.append((glued.group(1), glued.group(2)))
            consumed.add(index)
            index += 1
            continue
        if token.isdigit():
            letter = ''
            if index + 1 < len(tokens) and re.fullmatch(r'[a-z]', tokens[index + 1]):
                letter = tokens[index + 1]
                consumed.add(index + 1)
            numbers.append((token, letter))
            consumed.add(index)
            index += 2 if letter else 1
            continue
        index += 1
    return numbers, consumed


def _parsed_address(value):
    tokens = _address_tokens(value)
    numbers, consumed = _consume_houses(tokens)
    streets = [token for index, token in enumerate(tokens) if index not in consumed]
    return streets, numbers


def _blank(value):
    return value is None or value == '' or value == []


def _is_directory_website(value):
    return not match_domain(value) and bool((value or '').strip())


def _is_placeholder(lat, lon):
    return abs(lat - 58.0) < 1e-6 and abs(lon - 7.0) < 1e-6


def _is_lokalmat_default(lat, lon):
    return abs(lat - LOKALMAT_DEFAULT_LAT) < 0.0002 and abs(lon - LOKALMAT_DEFAULT_LON) < 0.0002


def _in_norway(lat, lon):
    return 57.5 <= lat <= 81.0 and 4.0 <= lon <= 34.0


def _to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _haversine_metres(left, right):
    lat1, lon1 = left
    lat2, lon2 = right
    radius = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    height = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * radius * math.asin(min(1.0, math.sqrt(height)))
