// GENERATED from docs/data/bovaer_processor_status.json – keep in sync
// (test/bovaer_processor_status_test.dart verifies). Every entry must cite
// at least one fetched source URL with date. Unknown = 'ukjent', never red.

class BovaerSource {
  final String url;
  final String date;
  final String note;
  const BovaerSource({required this.url, required this.date, required this.note});
}

class BovaerProcessorStatus {
  final String id;
  final String company;
  final String country;
  final List<String> aliases;
  final String role;
  /// bruker | har_brukt | forsok | stoppet | ukjent | ikke_tillatt
  final String status;
  /// red | yellow | green | none
  final String appColor;
  /// ISO date. Yellow rule: products made before this date may be affected.
  final String? producedBefore;
  final String statusDate;
  final List<BovaerSource> sources;
  final String noteNb;

  const BovaerProcessorStatus({
    required this.id,
    required this.company,
    required this.country,
    required this.aliases,
    required this.role,
    required this.status,
    required this.appColor,
    required this.producedBefore,
    required this.statusDate,
    required this.sources,
    required this.noteNb,
  });
}

/// Short, honest explanation shown with every Bovaer status (synced with JSON 'explanation').
const String bovaerExplanationNb = 'Bovaer-status bygger på offentlige kilder og oppdateres ukentlig. Risikoen gjelder produkter laget før stoppdatoen. Ost, smør, melkepulver og andre varer med lang holdbarhet kan fortsatt ligge i butikk – sjekk produksjons-/pakkedato. For importvarer: sjekk landkoden i det ovale stempelet (f.eks. DK, NO, FI). «Ukjent» betyr at vi ikke har funnet en pålitelig kilde verken for eller mot.';
const String bovaerExplanationEn = 'Bovaer status is based on public sources and updated weekly. The risk applies to products made before the stop date. Cheese, butter, milk powder and other long-shelf-life products may still be in shops – check the production/packing date. For imports, check the country code in the oval stamp (e.g. DK, NO, FI). \'Unknown\' means we have found no reliable source either way.';

const List<BovaerProcessorStatus> bovaerProcessorStatuses = [
  BovaerProcessorStatus(
    id: 'no_tine',
    company: 'TINE SA',
    country: 'NO',
    aliases: ['tine', 'jarlsberg', 'norvegia'],
    role: 'processor',
    status: 'stoppet',
    appColor: 'yellow',
    producedBefore: '2026-01-22',
    statusDate: '2026-01-22',
    sources: [
      BovaerSource(url: 'https://www.tine.no/presserom/nyhetsarkiv/tine-stanser-bruk-av-melk-fra-kyr-som-er-foret-med-bovaer', date: '2026-01-22', note: 'TINE stanser bruk av melk fra kyr foret med Bovaer.'),
      BovaerSource(url: 'https://medlem.tine.no/aktuelt-fra-tine/bruk-av-bovaer-pa-norske-garder-settes-pa-pause', date: '2025-11-12', note: 'Norsk melkeråvare pauser Bovaer på ca. 70 gårder; kontrollert forsøk ved NMBU fortsetter.'),
      BovaerSource(url: 'https://borsen.dagbladet.no/nyheter/raser-mot-tine-svartelistet/84039624', date: '2025-12-31', note: 'TINE bekrefter at NMBU-melk inngikk i TINEs ordinære melkestrøm.'),
    ],
    noteNb: 'Bovaer pauset på gårdene 12.11.2025; NMBU-forsøksmelk inngikk i TINEs ordinære melkestrøm til TINE stanset 22.1.2026. Gul: produkter produsert før 22.1.2026.',
  ),
  BovaerProcessorStatus(
    id: 'no_norsk_melkeravare',
    company: 'Norsk melkeråvare (NMR)',
    country: 'NO',
    aliases: ['norsk melkeråvare'],
    role: 'raw_milk_supplier',
    status: 'stoppet',
    appColor: 'yellow',
    producedBefore: '2026-01-22',
    statusDate: '2026-02-04',
    sources: [
      BovaerSource(url: 'https://medlem.tine.no/aktuelt-fra-tine/bruk-av-bovaer-pa-norske-garder-settes-pa-pause', date: '2025-11-12', note: 'Norsk melkeråvare pauser Bovaer på ca. 70 gårder; kontrollert forsøk ved NMBU fortsetter.'),
      BovaerSource(url: 'https://medlem.tine.no/om-oss/om-norsk-melker%C3%A5vare/slik-er-melkeprisen-bygd-opp', date: 'udatert', note: 'Norsk melkeråvare selger råmelk til TINE, Synnøve Finden, Normilk, Q-Meieriene, Rørosmeieriet, Mondelēz Norge og Valdresmeieriet.'),
      BovaerSource(url: 'https://www.bondebladet.no/felles-meieri-nei-til-bovaer/s/5-150-146202', date: '2026-02-04', note: 'Tine, Q, Synnøve Finden, Normilk, Mondelez og Rørosmeieriet: ingen ønsker gjeninnføring; kriterier ikke oppfylt.'),
      BovaerSource(url: 'https://www.q-meieriene.no/nyheter/q-fansen-har-blitt-hort', date: '2025-11-12', note: 'NMR stoppet Bovaer på gårdene 12.11.2025; Q-bønder ikke brukt Bovaer siden 2024.'),
      BovaerSource(url: 'https://www.tine.no/presserom/nyhetsarkiv/tine-stanser-bruk-av-melk-fra-kyr-som-er-foret-med-bovaer', date: '2026-01-22', note: 'TINE tar ikke lenger imot melk fra kyr foret med Bovaer (NMBU-forsøksmelk).'),
    ],
    noteNb: 'Selger råmelk til alle meierier i Norge. Bovaer stoppet på gårdene 12.11.2025; NMBU-forsøksmelk gikk til TINE til 22.01.2026. Gul: produkter produsert før 22.01.2026.',
  ),
  BovaerProcessorStatus(
    id: 'no_q_meieriene',
    company: 'Q-Meieriene (Kavli Norge)',
    country: 'NO',
    aliases: ['q-meieriene', 'q meieriene'],
    role: 'processor',
    status: 'stoppet',
    appColor: 'yellow',
    producedBefore: '2026-01-22',
    statusDate: '2026-01-22',
    sources: [
      BovaerSource(url: 'https://kommunikasjon.ntb.no/pressemelding/17998816/pruduktnyheter-fra-q-q-klimamelk-et-naturlig-valg-for-den-klimabevisste?lang=no&publisherId=89709', date: '2023-09-12', note: 'Q Klimamelk fra 3 Q-gårder med metanhemmende fôrtilskudd, lansert 17.9.2023.'),
      BovaerSource(url: 'https://www.q-meieriene.no/nyheter/q-fansen-har-blitt-hort', date: '2025-11-12', note: 'Q-bønder ikke brukt Bovaer siden 2024; NMR-andelen nå også uten Bovaer.'),
      BovaerSource(url: 'https://www.q-meieriene.no/om-q-meieriene/apenhetsloven', date: '2026-06-26', note: 'Q-Meieriene eies 100 % av Kavli Norge AS.'),
      BovaerSource(url: 'https://www.q-meieriene.no/q-garden', date: 'udatert (lest 2026-10-31)', note: 'Q-Meieriene kjøper råmelk fra Norsk melkeråvare (via TINE) for å dekke etterspørselen.'),
      BovaerSource(url: 'https://medlem.tine.no/om-oss/om-norsk-melker%C3%A5vare/slik-er-melkeprisen-bygd-opp', date: 'udatert (lest 2026-10-31)', note: 'Norsk melkeråvare selger råmelk til TINE, Q-Meieriene, Synnøve Finden, Normilk, Rørosmeieriet, Mondelēz Norge og Valdresmeieriet.'),
      BovaerSource(url: 'https://www.tine.no/presserom/nyhetsarkiv/tine-stanser-bruk-av-melk-fra-kyr-som-er-foret-med-bovaer', date: '2026-01-22', note: 'TINE tar ikke lenger imot melk fra kyr foret med Bovaer (NMBU-forsøksmelk).'),
    ],
    noteNb: 'Egne Q-bønder sluttet med Bovaer i 2024, og NMR stoppet på gårdene 12.11.2025. Men Q kjøper også råmelk fra Norsk melkeråvare/TINE, og NMBU-forsøksmelk gikk i melkestrømmen til TINE stanset 22.01.2026. Derfor samme regel som NMR/TINE: gul for produkter produsert før 22.01.2026.',
  ),
  BovaerProcessorStatus(
    id: 'no_kavli',
    company: 'Kavli Norge',
    country: 'NO',
    aliases: ['kavli'],
    role: 'brand_owner',
    status: 'ukjent',
    appColor: 'yellow',
    producedBefore: '2026-01-22',
    statusDate: '2026-01-22',
    sources: [
      BovaerSource(url: 'https://www.q-meieriene.no/om-q-meieriene/apenhetsloven', date: '2026-06-26', note: 'Q-Meieriene eies 100 % av Kavli Norge AS.'),
      BovaerSource(url: 'https://www.q-meieriene.no/nyheter/q-fansen-har-blitt-hort', date: '2025-11-12', note: 'Q-bønder ikke brukt Bovaer siden 2024; NMR-andelen nå også uten Bovaer.'),
      BovaerSource(url: 'https://www.q-meieriene.no/q-garden', date: 'udatert (lest 2026-10-31)', note: 'Q-Meieriene kjøper råmelk fra Norsk melkeråvare (via TINE) for å dekke etterspørselen.'),
      BovaerSource(url: 'https://www.tine.no/presserom/nyhetsarkiv/tine-stanser-bruk-av-melk-fra-kyr-som-er-foret-med-bovaer', date: '2026-01-22', note: 'TINE tar ikke lenger imot melk fra kyr foret med Bovaer (NMBU-forsøksmelk).'),
    ],
    noteNb: 'Eier Q-Meieriene; følger Q-regelen (produsert før 22.01.2026). Egen Kavli-uttalelse om Bovaer ikke funnet.',
  ),
  BovaerProcessorStatus(
    id: 'no_synnove',
    company: 'Synnøve Finden',
    country: 'NO',
    aliases: ['synnøve', 'synnøve finden', 'synnove'],
    role: 'processor',
    status: 'ukjent',
    appColor: 'yellow',
    producedBefore: '2026-01-22',
    statusDate: '2026-02-04',
    sources: [
      BovaerSource(url: 'https://www.synnove.no/sporsmal-og-svar-om-selskapet/', date: 'udatert', note: '\'Synnøve kjøper melk fra Tine.\''),
      BovaerSource(url: 'https://medlem.tine.no/om-oss/om-norsk-melker%C3%A5vare/slik-er-melkeprisen-bygd-opp', date: 'udatert', note: 'Norsk melkeråvare selger råmelk til TINE, Synnøve Finden, Normilk, Q-Meieriene, Rørosmeieriet, Mondelēz Norge og Valdresmeieriet.'),
      BovaerSource(url: 'https://www.bondebladet.no/felles-meieri-nei-til-bovaer/s/5-150-146202', date: '2026-02-04', note: 'Tine, Q, Synnøve Finden, Normilk, Mondelez og Rørosmeieriet: ingen ønsker gjeninnføring; kriterier ikke oppfylt.'),
      BovaerSource(url: 'https://www.q-meieriene.no/nyheter/q-fansen-har-blitt-hort', date: '2025-11-12', note: 'NMR stoppet Bovaer på gårdene 12.11.2025; Q-bønder ikke brukt Bovaer siden 2024.'),
      BovaerSource(url: 'https://www.tine.no/presserom/nyhetsarkiv/tine-stanser-bruk-av-melk-fra-kyr-som-er-foret-med-bovaer', date: '2026-01-22', note: 'TINE tar ikke lenger imot melk fra kyr foret med Bovaer (NMBU-forsøksmelk).'),
    ],
    noteNb: 'Kjøper melk fra Tine/NMR. Ingen egen offentlig Bovaer-uttalelse funnet; deltok på NMR-møtet. Gul fordi NMR-råmelk kan ha inneholdt Bovaer-melk; om NMBU-melk gikk til andre enn TINE etter 12.11.2025 er ukjent.',
  ),
  BovaerProcessorStatus(
    id: 'no_normilk',
    company: 'Normilk',
    country: 'NO',
    aliases: ['normilk'],
    role: 'processor',
    status: 'ukjent',
    appColor: 'yellow',
    producedBefore: '2026-01-22',
    statusDate: '2026-02-04',
    sources: [
      BovaerSource(url: 'https://medlem.tine.no/om-oss/om-norsk-melker%C3%A5vare/slik-er-melkeprisen-bygd-opp', date: 'udatert', note: 'Norsk melkeråvare selger råmelk til TINE, Synnøve Finden, Normilk, Q-Meieriene, Rørosmeieriet, Mondelēz Norge og Valdresmeieriet.'),
      BovaerSource(url: 'https://www.bondebladet.no/felles-meieri-nei-til-bovaer/s/5-150-146202', date: '2026-02-04', note: 'Tine, Q, Synnøve Finden, Normilk, Mondelez og Rørosmeieriet: ingen ønsker gjeninnføring; kriterier ikke oppfylt.'),
      BovaerSource(url: 'https://www.q-meieriene.no/nyheter/q-fansen-har-blitt-hort', date: '2025-11-12', note: 'NMR stoppet Bovaer på gårdene 12.11.2025; Q-bønder ikke brukt Bovaer siden 2024.'),
      BovaerSource(url: 'https://www.tine.no/presserom/nyhetsarkiv/tine-stanser-bruk-av-melk-fra-kyr-som-er-foret-med-bovaer', date: '2026-01-22', note: 'TINE tar ikke lenger imot melk fra kyr foret med Bovaer (NMBU-forsøksmelk).'),
    ],
    noteNb: 'NMR-kunde; ingen egen uttalelse funnet.',
  ),
  BovaerProcessorStatus(
    id: 'no_mondelez',
    company: 'Mondelēz Norge',
    country: 'NO',
    aliases: ['freia', 'mondelez'],
    role: 'processor',
    status: 'ukjent',
    appColor: 'yellow',
    producedBefore: '2026-01-22',
    statusDate: '2026-02-04',
    sources: [
      BovaerSource(url: 'https://medlem.tine.no/om-oss/om-norsk-melker%C3%A5vare/slik-er-melkeprisen-bygd-opp', date: 'udatert', note: 'Norsk melkeråvare selger råmelk til TINE, Synnøve Finden, Normilk, Q-Meieriene, Rørosmeieriet, Mondelēz Norge og Valdresmeieriet.'),
      BovaerSource(url: 'https://www.bondebladet.no/felles-meieri-nei-til-bovaer/s/5-150-146202', date: '2026-02-04', note: 'Tine, Q, Synnøve Finden, Normilk, Mondelez og Rørosmeieriet: ingen ønsker gjeninnføring; kriterier ikke oppfylt.'),
      BovaerSource(url: 'https://www.q-meieriene.no/nyheter/q-fansen-har-blitt-hort', date: '2025-11-12', note: 'NMR stoppet Bovaer på gårdene 12.11.2025; Q-bønder ikke brukt Bovaer siden 2024.'),
      BovaerSource(url: 'https://www.tine.no/presserom/nyhetsarkiv/tine-stanser-bruk-av-melk-fra-kyr-som-er-foret-med-bovaer', date: '2026-01-22', note: 'TINE tar ikke lenger imot melk fra kyr foret med Bovaer (NMBU-forsøksmelk).'),
    ],
    noteNb: 'NMR-kunde (melk til sjokolade); ingen egen uttalelse funnet.',
  ),
  BovaerProcessorStatus(
    id: 'no_valdresmeieriet',
    company: 'Valdresmeieriet',
    country: 'NO',
    aliases: ['valdresmeieriet'],
    role: 'processor',
    status: 'ukjent',
    appColor: 'yellow',
    producedBefore: '2026-01-22',
    statusDate: 'udatert',
    sources: [
      BovaerSource(url: 'https://medlem.tine.no/om-oss/om-norsk-melker%C3%A5vare/slik-er-melkeprisen-bygd-opp', date: 'udatert', note: 'Norsk melkeråvare selger råmelk til TINE, Synnøve Finden, Normilk, Q-Meieriene, Rørosmeieriet, Mondelēz Norge og Valdresmeieriet.'),
      BovaerSource(url: 'https://www.q-meieriene.no/nyheter/q-fansen-har-blitt-hort', date: '2025-11-12', note: 'NMR stoppet Bovaer på gårdene 12.11.2025; Q-bønder ikke brukt Bovaer siden 2024.'),
      BovaerSource(url: 'https://www.tine.no/presserom/nyhetsarkiv/tine-stanser-bruk-av-melk-fra-kyr-som-er-foret-med-bovaer', date: '2026-01-22', note: 'TINE tar ikke lenger imot melk fra kyr foret med Bovaer (NMBU-forsøksmelk).'),
    ],
    noteNb: 'NMR-kunde; ingen egen uttalelse funnet.',
  ),
  BovaerProcessorStatus(
    id: 'no_fjordland',
    company: 'Fjordland',
    country: 'NO',
    aliases: ['fjordland'],
    role: 'processor',
    status: 'ukjent',
    appColor: 'yellow',
    producedBefore: '2026-01-22',
    statusDate: 'udatert',
    sources: [
      BovaerSource(url: 'https://www.fjordland.no/om-fjordland', date: 'udatert', note: 'Eies av TINE 51 %, Nortura 39 %, Hoff 10 %; produksjon hovedsakelig på eiernes anlegg.'),
      BovaerSource(url: 'https://www.tine.no/presserom/nyhetsarkiv/tine-stanser-bruk-av-melk-fra-kyr-som-er-foret-med-bovaer', date: '2026-01-22', note: 'TINE stanser bruk av melk fra kyr foret med Bovaer.'),
    ],
    noteNb: 'Eid av TINE (51 %), Nortura (39 %) og Hoff (10 %); produserer hovedsakelig på eiernes anlegg. Følger TINE-regelen: gul for produkter produsert før 22.01.2026.',
  ),
  BovaerProcessorStatus(
    id: 'no_ostecompagniet',
    company: 'OsteCompagniet',
    country: 'NO',
    aliases: ['ostecompagniet'],
    role: 'processor',
    status: 'ukjent',
    appColor: 'yellow',
    producedBefore: '2026-01-22',
    statusDate: '2020-05-25',
    sources: [
      BovaerSource(url: 'https://landbruk24.no/ostecompagniet-blir-en-del-av-tine/', date: '2020-05-25', note: 'OsteCompagniet integreres i TINE fra 1.7.2020.'),
      BovaerSource(url: 'https://www.tine.no/presserom/nyhetsarkiv/tine-stanser-bruk-av-melk-fra-kyr-som-er-foret-med-bovaer', date: '2026-01-22', note: 'TINE stanser bruk av melk fra kyr foret med Bovaer.'),
    ],
    noteNb: 'Del av TINE siden 1.7.2020; følger TINE-regelen (produsert før 22.01.2026). Importerte oster: sjekk landkoden i det ovale stempelet.',
  ),
  BovaerProcessorStatus(
    id: 'no_rorosmeieriet',
    company: 'Rørosmeieriet',
    country: 'NO',
    aliases: ['rørosmeieriet', 'røros'],
    role: 'processor',
    status: 'ikke_tillatt',
    appColor: 'green',
    producedBefore: null,
    statusDate: 'udatert',
    sources: [
      BovaerSource(url: 'https://rorosmeieriet.no/informasjon-om-okologisk-drift-og-metanhemmeren-bovaer/', date: 'udatert', note: 'Heløkologisk; syntetisk Bovaer ikke tillatt i økologisk drift; økologisk melk fra NMR hentes på egne ruter.'),
    ],
    noteNb: 'Heløkologisk; Bovaer ikke tillatt i økologisk drift; økologisk melk hentes separat.',
  ),
  BovaerProcessorStatus(
    id: 'dk_konvensjonelle_meierier',
    company: 'Danske konvensjonelle melkeprodusenter (sektor)',
    country: 'DK',
    aliases: [],
    role: 'sector',
    status: 'bruker',
    appColor: 'red',
    producedBefore: null,
    statusDate: '2026-10-08',
    sources: [
      BovaerSource(url: 'https://mgtp.dk/nyheder/2026/sep/udvidede-muligheder-for-at-undtage-koeer-fra-fodring-med-metanreduce-rende-foder-fra-oktober-2026', date: '2026-09-30', note: 'Krav i 2026: Bovaer 80 dager/år for konvensjonelle besetninger >50 årskyr; utvidet unntak fra okt. 2026.'),
      BovaerSource(url: 'https://www.sgav.dk/alle-nyheder/nyheder/2026/okt/ny-tilskudsordning-til-at-bruge-metanreducerende-foder-i-2027', date: '2026-10-08', note: '80-dagerskravet med 3-NOP fortsetter i 2027 for konvensjonelle besetninger med over 50 kyr. Tilskuddet gjelder bare frivillig bruk utover de 80 dagene, ikke selve kravet.'),
      BovaerSource(url: 'https://foedevarestyrelsen.dk/foder/markedsfoering-af-foder/fodertilsaetningsstoffer/bovaer', date: 'udatert (lest 2026-12-28)', note: 'Danske studier 2026-2028; første undersøkelse kunne verken påvise eller avvise sammenheng; neste delresultater 2027; EFSA ventes slutten av 2026. Siden sier fortsatt per 28.12.2026 at EFSA ventes slutten av 2026, men EFSA publiserte uttalelsen 18.12.2026.'),
      BovaerSource(url: 'https://dca.au.dk/aktuelt/nyheder/vis/artikel/ny-rapport-om-bovaer-ingen-samlet-stigning-i-doedelighed-eller-fald-i-maelkeydelse', date: '2026-05-01', note: 'AU-rapport (73 besetninger): ingen samlet økning i dødelighet/fall i ytelse, men alvorlige enkeltbesetninger og åpne spørsmål.'),
    ],
    noteNb: 'Lovkrav i 2026: Bovaer 80 dager/år (eller fettalternativ) for konvensjonelle besetninger >50 årskyr; unntak for syke dyr. Økologisk unntatt. SGAV 08.10.2026: 80-dagerskravet med 3-NOP fortsetter i 2027 uten kompensasjon for selve kravet. Tilskuddet gjelder bare frivillig bruk utover de 80 dagene.',
  ),
  BovaerProcessorStatus(
    id: 'dk_arla',
    company: 'Arla Foods (dansk konvensjonell melk)',
    country: 'DK',
    aliases: ['arla'],
    role: 'processor',
    status: 'bruker',
    appColor: 'red',
    producedBefore: null,
    statusDate: '2026-10-08',
    sources: [
      BovaerSource(url: 'https://mgtp.dk/nyheder/2026/sep/udvidede-muligheder-for-at-undtage-koeer-fra-fodring-med-metanreduce-rende-foder-fra-oktober-2026', date: '2026-09-30', note: 'Krav i 2026: Bovaer 80 dager/år for konvensjonelle besetninger >50 årskyr; utvidet unntak fra okt. 2026.'),
      BovaerSource(url: 'https://www.sgav.dk/alle-nyheder/nyheder/2026/okt/ny-tilskudsordning-til-at-bruge-metanreducerende-foder-i-2027', date: '2026-10-08', note: '80-dagerskravet med 3-NOP fortsetter i 2027 for konvensjonelle besetninger med over 50 kyr. Tilskuddet gjelder bare frivillig bruk utover de 80 dagene, ikke selve kravet.'),
      BovaerSource(url: 'https://psst-nyt.dk/arla-svarer-paa-pssts-afsloering-bovaer-reducerer-koeernes-klimaaftryk/', date: '2025-09-18', note: 'Arla Danmark (Rune Pedersen) sitert: Arla anbefaler andelshaverne Bovaer framfor ekstra fett. Sekundærkilde (Psst!) med ordrett svar.'),
      BovaerSource(url: 'https://our-company.dsm-firmenich.com/en/our-company/news/press-releases/legacy-archive/2022/arla-foods-and-dsm-start-large-scale-on-farm-pilot-to-reduce-greenhouse-gas-emissions.html', date: '2022-04-20', note: 'Arla/DSM-pilot: 10 000 kyr, 50+ gårder i Danmark, Sverige og Tyskland.'),
    ],
    noteNb: 'UTLEDET fra det danske kravet i 2026 (Bovaer 80 dager/år for konvensjonelle besetninger >50 årskyr, økologisk unntatt) og Arlas anbefaling til andelshaverne. Gjelder konvensjonell dansk Arla-melk; økologisk Arla er grønn. SGAV 08.10.2026: 80-dagerskravet med 3-NOP fortsetter i 2027 uten kompensasjon for selve kravet. Tilskuddet gjelder bare frivillig bruk utover de 80 dagene.',
  ),
  BovaerProcessorStatus(
    id: 'dk_lurpak',
    company: 'Lurpak (Arla)',
    country: 'DK',
    aliases: ['lurpak'],
    role: 'brand',
    status: 'bruker',
    appColor: 'red',
    producedBefore: null,
    statusDate: '2026-10-22',
    sources: [
      BovaerSource(url: 'https://mgtp.dk/nyheder/2026/sep/udvidede-muligheder-for-at-undtage-koeer-fra-fodring-med-metanreduce-rende-foder-fra-oktober-2026', date: '2026-09-30', note: 'Krav i 2026: Bovaer 80 dager/år for konvensjonelle besetninger >50 årskyr; utvidet unntak fra okt. 2026.'),
      BovaerSource(url: 'https://www.sgav.dk/alle-nyheder/nyheder/2026/okt/ny-tilskudsordning-til-at-bruge-metanreducerende-foder-i-2027', date: '2026-10-08', note: '80-dagerskravet med 3-NOP fortsetter i 2027 for konvensjonelle besetninger med over 50 kyr. Tilskuddet gjelder bare frivillig bruk utover de 80 dagene, ikke selve kravet.'),
      BovaerSource(url: 'https://www.arla.dk/om-arla/nyheder/2026/pressrelease/danmarks-smoerhovedstad-fejrer-125-aar-med-lurpak-3473794/', date: '2026-10-22', note: '97 % av Lurpak produseres på Arlas meieri i Holstebro; resten hos Thise, Nørup og Bornholms Andelsmejeri.'),
      BovaerSource(url: 'https://psst-nyt.dk/arla-svarer-paa-pssts-afsloering-bovaer-reducerer-koeernes-klimaaftryk/', date: '2025-09-18', note: 'Arla Danmark (Rune Pedersen) sitert: Arla anbefaler andelshaverne Bovaer framfor ekstra fett. Sekundærkilde (Psst!) med ordrett svar.'),
    ],
    noteNb: 'UTLEDET (ikke bekreftet per produkt): 97 % produseres i Holstebro av dansk Arla-melk, og konvensjonelle danske besetninger >50 kyr har krav om Bovaer i 2026. Økologisk Lurpak omfattes ikke. SGAV 08.10.2026: 80-dagerskravet med 3-NOP fortsetter i 2027 uten kompensasjon for selve kravet. Tilskuddet gjelder bare frivillig bruk utover de 80 dagene.',
  ),
  BovaerProcessorStatus(
    id: 'dk_castello',
    company: 'Castello / Puck (Arla)',
    country: 'DK',
    aliases: ['castello', 'puck'],
    role: 'brand',
    status: 'ukjent',
    appColor: 'yellow',
    producedBefore: null,
    statusDate: '2026-10-22',
    sources: [
      BovaerSource(url: 'https://www.arla.dk/om-arla/nyheder/2026/pressrelease/danmarks-smoerhovedstad-fejrer-125-aar-med-lurpak-3473794/', date: '2026-10-22', note: 'Arla oppgir Arla, Lurpak, Puck og Castello som egne merker.'),
      BovaerSource(url: 'https://our-company.dsm-firmenich.com/en/our-company/news/press-releases/legacy-archive/2022/arla-foods-and-dsm-start-large-scale-on-farm-pilot-to-reduce-greenhouse-gas-emissions.html', date: '2022-04-20', note: 'Arla/DSM-pilot: 10 000 kyr, 50+ gårder i Danmark, Sverige og Tyskland.'),
      BovaerSource(url: 'https://mgtp.dk/nyheder/2026/sep/udvidede-muligheder-for-at-undtage-koeer-fra-fodring-med-metanreduce-rende-foder-fra-oktober-2026', date: '2026-09-30', note: 'Krav i 2026: Bovaer 80 dager/år for konvensjonelle besetninger >50 årskyr; utvidet unntak fra okt. 2026.'),
    ],
    noteNb: 'Castello og Puck er Arla-merker (Arla DK 22.10.2026). Produksjonssted og melkeopprinnelse per produkt er ikke dokumentert. Gul inntil opprinnelse er avklart.',
  ),
  BovaerProcessorStatus(
    id: 'se_arla',
    company: 'Arla Foods (Sverige)',
    country: 'SE',
    aliases: ['arla', 'yoggi', 'bregott', 'keso', 'finello', 'arla ko'],
    role: 'processor',
    status: 'forsok',
    appColor: 'yellow',
    producedBefore: null,
    statusDate: '2022-04-20',
    sources: [
      BovaerSource(url: 'https://our-company.dsm-firmenich.com/en/our-company/news/press-releases/legacy-archive/2022/arla-foods-and-dsm-start-large-scale-on-farm-pilot-to-reduce-greenhouse-gas-emissions.html', date: '2022-04-20', note: 'Arla/DSM-pilot: 10 000 kyr, 50+ gårder i Danmark, Sverige og Tyskland.'),
      BovaerSource(url: 'https://www.arla.se/produkter/yoggi/', date: 'udatert (lest 2026-11-02)', note: 'Siden presenterer Yoggi som et Arla-merke, men oppgir ikke melkens opprinnelsesland og nevner ikke Sverigekannan.'),
    ],
    noteNb: 'Inngikk i 2022-piloten; nåværende bruk i Sverige ukjent / ikke dokumentert. Yoggi, Bregott, Keso, Finello og Arla Ko følger samme vurdering.',
  ),
  BovaerProcessorStatus(
    id: 'de_arla',
    company: 'Arla Foods (Tyskland)',
    country: 'DE',
    aliases: ['arla', 'buko'],
    role: 'processor',
    status: 'forsok',
    appColor: 'yellow',
    producedBefore: null,
    statusDate: '2022-04-20',
    sources: [
      BovaerSource(url: 'https://our-company.dsm-firmenich.com/en/our-company/news/press-releases/legacy-archive/2022/arla-foods-and-dsm-start-large-scale-on-farm-pilot-to-reduce-greenhouse-gas-emissions.html', date: '2022-04-20', note: 'Arla/DSM-pilot: 10 000 kyr, 50+ gårder i Danmark, Sverige og Tyskland.'),
    ],
    noteNb: 'Inngikk i 2022-piloten; nåværende bruk i Tyskland ukjent / ikke dokumentert. Buko følger samme vurdering.',
  ),
  BovaerProcessorStatus(
    id: 'gb_arla',
    company: 'Arla Foods UK',
    country: 'GB',
    aliases: ['arla', 'cravendale', 'tickler'],
    role: 'processor',
    status: 'stoppet',
    appColor: 'yellow',
    producedBefore: '2025-11-09',
    statusDate: '2025-11-09',
    sources: [
      BovaerSource(url: 'https://www.farminguk.com/news/arla-trial-sees-30-farmers-use-feed-additive-to-cut-emissions_65701.html', date: '2024-11-26', note: 'Arla UK-forsøk på 30 gårder sammen med Morrisons, Aldi og Tesco.'),
      BovaerSource(url: 'https://www.farminguk.com/news/arla-ends-methane-reducing-cow-feed-trial-as-review-begins_67520.html', date: '2025-11-09', note: 'Arla UK-forsøket avsluttet; resultater gjennomgås.'),
      BovaerSource(url: 'https://www.arlafoods.co.uk/arla-bovaer-statement/', date: 'udatert (lest 2026-10-25)', note: '\'Our UK projects on methane-reducing supplements have now ended.\''),
    ],
    noteNb: 'Forsøk på 30 gårder fra nov. 2024; avsluttet (rapportert 9.11.2025). Eksakt sluttdato ukjent – datoen er publiseringsdato. Cravendale og Tickler følger samme regel: produkter laget før 09.11.2025. Kildene navngir ikke disse merkene.',
  ),
  BovaerProcessorStatus(
    id: 'gb_tesco',
    company: 'Tesco',
    country: 'GB',
    aliases: ['tesco'],
    role: 'retailer',
    status: 'forsok',
    appColor: 'yellow',
    producedBefore: '2025-11-09',
    statusDate: '2024-11-26',
    sources: [
      BovaerSource(url: 'https://www.farminguk.com/news/arla-trial-sees-30-farmers-use-feed-additive-to-cut-emissions_65701.html', date: '2024-11-26', note: 'Arla UK-forsøk på 30 gårder sammen med Morrisons, Aldi og Tesco.'),
      BovaerSource(url: 'https://www.farminguk.com/news/arla-ends-methane-reducing-cow-feed-trial-as-review-begins_67520.html', date: '2025-11-09', note: 'Arla UK-forsøket avsluttet; resultater gjennomgås.'),
    ],
    noteNb: 'Partner i Arla-forsøket (Arla-levert melk).',
  ),
  BovaerProcessorStatus(
    id: 'gb_aldi',
    company: 'Aldi UK',
    country: 'GB',
    aliases: ['aldi'],
    role: 'retailer',
    status: 'forsok',
    appColor: 'yellow',
    producedBefore: '2025-11-09',
    statusDate: '2024-11-26',
    sources: [
      BovaerSource(url: 'https://www.farminguk.com/news/arla-trial-sees-30-farmers-use-feed-additive-to-cut-emissions_65701.html', date: '2024-11-26', note: 'Arla UK-forsøk på 30 gårder sammen med Morrisons, Aldi og Tesco.'),
      BovaerSource(url: 'https://www.farminguk.com/news/arla-ends-methane-reducing-cow-feed-trial-as-review-begins_67520.html', date: '2025-11-09', note: 'Arla UK-forsøket avsluttet; resultater gjennomgås.'),
    ],
    noteNb: 'Partner i Arla-forsøket.',
  ),
  BovaerProcessorStatus(
    id: 'gb_morrisons',
    company: 'Morrisons',
    country: 'GB',
    aliases: ['morrisons'],
    role: 'retailer',
    status: 'forsok',
    appColor: 'yellow',
    producedBefore: '2025-11-09',
    statusDate: '2024-11-26',
    sources: [
      BovaerSource(url: 'https://www.farminguk.com/news/arla-trial-sees-30-farmers-use-feed-additive-to-cut-emissions_65701.html', date: '2024-11-26', note: 'Arla UK-forsøk på 30 gårder sammen med Morrisons, Aldi og Tesco.'),
      BovaerSource(url: 'https://www.farminguk.com/news/arla-ends-methane-reducing-cow-feed-trial-as-review-begins_67520.html', date: '2025-11-09', note: 'Arla UK-forsøket avsluttet; resultater gjennomgås.'),
    ],
    noteNb: 'Partner i Arla-forsøket.',
  ),
  BovaerProcessorStatus(
    id: 'nl_frieslandcampina',
    company: 'FrieslandCampina',
    country: 'NL',
    aliases: ['frieslandcampina', 'campina', 'friesche vlag', 'chocomel', 'mona', 'milner', 'valess', 'vifit', 'optimel', 'fristi', 'landliebe'],
    role: 'processor',
    status: 'bruker',
    appColor: 'yellow',
    producedBefore: null,
    statusDate: '2026',
    sources: [
      BovaerSource(url: 'https://www.frieslandcampina.com/news/large-scale-pilot-proves-methane-reducing-feed-additive-bovaer-is-ready-for-roll-out-in-the-netherlands/', date: '2023-03-30', note: 'FrieslandCampina-pilot 2022: 158 gårder, 20 000 kyr; åpner for utrulling.'),
      BovaerSource(url: 'https://veeteelt.nl/zuivel/frieslandcampina-vergoedt-inzet-bovaer-bij-600-veehouders', date: 'udatert (lest 2026-10-31)', note: 'FrieslandCampina betaler ca. 600 melkebønder for å bruke Bovaer; ingen egen melkestrøm (blandes med vanlig melk).'),
      BovaerSource(url: 'https://www.dsm-firmenich.com/en/businesses/taste-texture-health/news-events/articles/dairy/20000-cows-18-months-what-large-scale-farm-data-tells-us-about-bovaer-in-the-netherlands.html', date: 'udatert (lest 2026-10-31)', note: 'Mange pilotgårder har fortsatt med Bovaer i over 4 år; FC-utviklingsgruppe betaler for Bovaer (Foqus planet).'),
    ],
    noteNb: 'Frivillig bruk hos en del medlemmer (ca. 600 gårder i utviklingsgruppe), uten egen melkestrøm. Gul (ikke rød) fordi bare en del av melken er berørt; omfang per produkt ukjent. Chocomel, Mona, Milner, Valess, Vifit, Optimel, Fristi og Landliebe følger samme vurdering. Kildene oppgir ikke bruk per merke. Napolact og Zuzu har ingen kilde og er ikke alias. Landlistene for Ungarn og Romania har ikke FrieslandCampina-merker.',
  ),
  BovaerProcessorStatus(
    id: 'fi_valio',
    company: 'Valio',
    country: 'FI',
    aliases: ['valio', 'oltermanni', 'gefilus'],
    role: 'processor',
    status: 'stoppet',
    appColor: 'yellow',
    producedBefore: '2026-02-09',
    statusDate: '2026-12-21',
    sources: [
      BovaerSource(url: 'https://www.valio.fi/artikkelit/tietoa-bovaer-rehunlisasta/', date: '2026-12-21', note: 'Siden er datert 21.12.2026 med tittelen «EFSA:n uudelleen arvioinnin tulokset 3-NOPin käytöstä». Valio skriver at EFSA publiserte uttalelsen 18.12.2026, at Valio går gjennom rapporten før de kommenterer nærmere, at 3-NOP ikke er i bruk på Valios melkegårder, og at Valio foreløpig ikke har noe nytt å fortelle. Siden sier fortsatt at piloten på noen titalls gårder ble avbrutt på grunn av EFSAs revurdering, men nevner ikke lenger 9.2.2026 eller 2022.'),
      BovaerSource(url: 'https://www.maaseuduntulevaisuus.fi/maatalous/9c807679-074a-40b9-89f7-3153875a9e85', date: '2026-02-09', note: 'Publisert 09.02.2026: Valio har besluttet å avbryte piloten.'),
      BovaerSource(url: 'https://yle.fi/a/74-20209307', date: '2026-02-10', note: 'Pilot på noen titalls gårder siden 2022, avbrytes inntil videre i påvente av EFSA. Maaseudun Tulevaisuus meldte det først.'),
      BovaerSource(url: 'https://www.atria.fi/vastuullista-ruokaa/boaver/', date: 'udatert (lest 2026-10-31)', note: 'Atria: Valio stanset Bovaer i februar 2026.'),
    ],
    noteNb: 'Pilot på noen titalls gårder siden 2022, stanset 9.2.2026 i påvente av EFSA. Valio 21.12.2026: 3-NOP er ikke i bruk på Valios melkegårder, og Valio går gjennom EFSA-rapporten.',
  ),
  BovaerProcessorStatus(
    id: 'it_parmalat',
    company: 'Parmalat (Lactalis)',
    country: 'IT',
    aliases: ['parmalat'],
    role: 'processor',
    status: 'forsok',
    appColor: 'yellow',
    producedBefore: null,
    statusDate: '2023-09-04',
    sources: [
      BovaerSource(url: 'https://www.dsm-firmenich.com/anh/news/press-releases/2023/2023-09-04-trials-confirm-efficacy-of-a-methane-reducing-feed-supplement-for-ruminants-in-achieving-reductions-in-methane-emissions-by-dairy-cows.html', date: '2023-09-04', note: 'Parmalat (Lactalis) – forsøk ved Università Cattolica CERZOO i Italia.'),
    ],
    noteNb: 'Forsøk på universitetsgård 2023. Om melken gikk til Parmalat-produkter er ukjent.',
  ),
  BovaerProcessorStatus(
    id: 'fr_bel',
    company: 'Groupe Bel',
    country: 'FR',
    aliases: ['babybel', 'bel', 'boursin', 'kiri'],
    role: 'processor',
    status: 'bruker',
    appColor: 'yellow',
    producedBefore: null,
    statusDate: '2026-03',
    sources: [
      BovaerSource(url: 'https://www.groupe-bel.com/en/newsroom/press-releases/promising-pilot-test-to-reduce-enteric-methane-emissions-from-dairy-cows/', date: '2023-10-26', note: 'Bel/APBO-pilot på 5 gårder i Frankrike; utrulling i Bels slovakiske melkebasseng (Babybel til UK, DE, CZ, SK).'),
      BovaerSource(url: 'https://library.edf.org/AssetLink/8nr03m7f1762xjs6h557851a3a5k3x3s.pdf', date: '2026-03', note: 'Bel: Bovaer rullet ut i slovakisk melkebasseng (2023) og tilbudt franske bønder fra 2024; insentivprogram \'Mon BB Lait durable\' fra juni 2025.'),
    ],
    noteNb: 'Frivillig bruk hos en del melkeleverandører i Slovakia og Frankrike (Babybel, Kiri, Boursin). Gul fordi omfang per produkt er ukjent.',
  ),
  BovaerProcessorStatus(
    id: 'ie_ornua',
    company: 'Ornua / Kerrygold',
    country: 'IE',
    aliases: ['ornua', 'kerrygold'],
    role: 'processor',
    status: 'ukjent',
    appColor: 'none',
    producedBefore: null,
    statusDate: '2024-12-18',
    sources: [
      BovaerSource(url: 'https://www.farmersjournal.ie/dairy/news/getting-rid-of-bovaer-is-not-an-option-ornua-848910', date: '2024-12-18', note: 'Ornua: å forkaste Bovaer er ikke et alternativ nå. Ingen dokumentert bruk i Kerrygold-melk.'),
    ],
    noteNb: 'Ingen dokumentert bruk i Kerrygold-melk. Ornua uttalte (des. 2024) at Bovaer ikke kan avskrives. Ikke flagg uten kilde.',
  ),
  BovaerProcessorStatus(
    id: 'dk_arla_okologisk',
    company: 'Arla økologisk',
    country: 'DK',
    aliases: ['arla øko', 'arla økologisk', 'arla ekologisk', 'arla organic'],
    role: 'brand',
    status: 'ikke_tillatt',
    appColor: 'green',
    producedBefore: null,
    statusDate: '2026-09-30',
    sources: [
      BovaerSource(url: 'https://mgtp.dk/nyheder/2026/sep/udvidede-muligheder-for-at-undtage-koeer-fra-fodring-med-metanreduce-rende-foder-fra-oktober-2026', date: '2026-09-30', note: 'Det danske kravet gjelder konvensjonelle besetninger; økologiske er unntatt.'),
      BovaerSource(url: 'https://www.soilassociation.org/news-events-and-resources/latest-news-and-insight/soil-association-response-to-questions-about-bovaer-and-organic/', date: '2024-12-02', note: 'Bovaer er ikke tillatt i økologisk produksjon; Arlas økologiske melk holdes adskilt og revideres.'),
    ],
    noteNb: 'Bovaer er ikke tillatt i økologisk drift, og økologiske danske besetninger er unntatt fra kravet.',
  ),
  BovaerProcessorStatus(
    id: 'dk_thise',
    company: 'Thise Mejeri',
    country: 'DK',
    aliases: ['thise'],
    role: 'processor',
    status: 'ikke_tillatt',
    appColor: 'green',
    producedBefore: null,
    statusDate: 'udatert',
    sources: [
      BovaerSource(url: 'https://thise.dk/', date: 'udatert (lest 2026-12-28)', note: 'Avsnitt «Får Thises køer Bovaer?»: økologiske kyr får ikke Bovaer i fôret; Thise-produkter lages fortsatt av økologisk melk fra kyr som ikke fôres med Bovaer; Bovaer er ikke tillatt i økologisk drift. Forsiden sier også at alle melkeleverandører til Thise er økologiske.'),
    ],
    noteNb: 'Økologiske kyr får ikke Bovaer i fôret. Thise-produkter lages fortsatt av økologisk melk fra kyr som ikke fôres med Bovaer. Bovaer er ikke tillatt i økologisk drift. Alle melkeleverandører til Thise er økologiske.',
  ),
  BovaerProcessorStatus(
    id: 'gb_muller',
    company: 'Müller (UK)',
    country: 'GB',
    aliases: ['müller', 'muller', 'müllermilch'],
    role: 'processor',
    status: 'ukjent',
    appColor: 'none',
    producedBefore: null,
    statusDate: 'udatert',
    sources: [
      BovaerSource(url: 'https://www.schoolmilkservices.co.uk/bovaer.php', date: 'udatert (lest 2026-10-31)', note: 'Sekundærkilde som siterer Müller: Müller Direct-bønder bruker ikke Bovaer, men Müller har samarbeidet om det med noen detaljhandelspartnere.'),
    ],
    noteNb: 'Ingen pålitelig kilde for Bovaer i Müller-produkter; Müller sier egne direkte-bønder ikke bruker det. Ukjent – ikke rød.',
  ),
  BovaerProcessorStatus(
    id: 'de_dmk',
    company: 'DMK (nå del av Arla)',
    country: 'DE',
    aliases: ['dmk', 'milram', 'oldenburger'],
    role: 'processor',
    status: 'ukjent',
    appColor: 'none',
    producedBefore: null,
    statusDate: '2026-06-01',
    sources: [
      BovaerSource(url: 'https://www.interest.co.nz/sites/default/files/2026-08/RaboResearch_Global-Dairy-Top-20-M%26A-and-specialization-reshape-the-rankings_Fuess-Booijink_Aug2026.pdf', date: '2026-08', note: 'Arla og DMK fusjonerte 1.6.2026 under navnet Arla Foods.'),
    ],
    noteNb: 'Fusjonert med Arla 1.6.2026. Ingen kilde funnet for Bovaer-bruk i DMK-melk. Ukjent.',
  ),
  BovaerProcessorStatus(
    id: 'fr_danone',
    company: 'Danone',
    country: 'FR',
    aliases: ['danone', 'activia', 'actimel'],
    role: 'processor',
    status: 'ukjent',
    appColor: 'none',
    producedBefore: null,
    statusDate: '2025-06-04',
    sources: [
      BovaerSource(url: 'https://www.dairyreporter.com/Article/2025/06/04/agropur-savencia-join-edf-methane-mitigation-initiative-dairy-methane-action-alliance/', date: '2025-06-04', note: 'Danone har testet Bovaer; ingen opplysning om nåværende bruk eller hvilke produkter.'),
    ],
    noteNb: 'Har testet Bovaer (uten sted/dato oppgitt); ingen kilde for nåværende bruk. Ukjent.',
  ),
  BovaerProcessorStatus(
    id: 'se_skanemejerier',
    company: 'Skånemejerier',
    country: 'SE',
    aliases: ['skånemejerier', 'skanemejerier', 'lindahls'],
    role: 'processor',
    status: 'ukjent',
    appColor: 'none',
    producedBefore: null,
    statusDate: '2025-01-21',
    sources: [
      BovaerSource(url: 'https://konsumentkontakt.lindahlskvarg.se/org/skanemejerier-forsaljning-c60p/d/bovear-so03/', date: '2025-01-21', note: 'Skånemejerier Försäljning AB (Lindahls-kanalen): ingen leverandør bruker Bovaer, og ingen forsøk er planlagt.'),
      BovaerSource(url: 'https://konsumentkontakt.skanemejerier.se/org/skanemejerier/d/bovaer-2bmt/', date: '2024-12-11', note: 'Samme ikke-bruk. De skriver også at de vurderer om metanreduserende fôrtilskudd kan brukes senere.'),
    ],
    noteNb: 'Selskapet skrev 21.1.2025 at ingen leverandører bruker Bovaer og at ingen forsøk er planlagt. 11.12.2024 skrev de også at de vurderer eventuell senere bruk. Ikke grønn: utsagnene er ikke oppdatert i 2026. Ikke rød: ingen kilde for bruk. Ukjent.',
  ),
  BovaerProcessorStatus(
    id: 'fr_savencia',
    company: 'Savencia',
    country: 'FR',
    aliases: ['savencia'],
    role: 'processor',
    status: 'har_brukt',
    appColor: 'yellow',
    producedBefore: null,
    statusDate: '2026-06-01',
    sources: [
      BovaerSource(url: 'https://www.dsm-firmenich.com/en/businesses/taste-texture-health/news-events/articles/dairy/what-dairy-farmers-actually-experienced-using-bovaer.html', date: '2026-06-01', note: 'Savencia ledet et feltprogram på 17 gårder i Frankrike og Polen, fra tidlig 2023 til slutten av 2024, med vekslende perioder med og uten Bovaer.'),
    ],
    noteNb: 'Dokumentert delvis bruk i et avsluttet feltprogram (17 gårder, Frankrike og Polen, tidlig 2023 til slutten av 2024). Kilden sier ikke at all Savencia-melk var berørt, og ikke om bruken fortsatte etter 2024. Gul, ikke rød. Ost og pulver kan ligge lenge i butikk – sjekk produksjons-/pakkedato og landkoden i det ovale stempelet.',
  ),
];

bool _aliasMatches(String text, String alias) {
  final a = alias.trim().toLowerCase();
  if (a.isEmpty) return false;
  // Whole-word match so 'tine' does not hit 'Valentine'/'Martine'.
  final pattern = RegExp('(^|[^a-z0-9æøåäöü])${RegExp.escape(a)}(\$|[^a-z0-9æøåäöü])');
  return pattern.hasMatch(text.toLowerCase());
}

/// Returns the status entries matching brand/producer text for a country.
List<BovaerProcessorStatus> findBovaerProcessorStatuses(String text, {String? country}) {
  final c = country?.toUpperCase();
  return bovaerProcessorStatuses.where((e) {
    if (c != null && e.country != c) return false;
    return e.aliases.any((a) => _aliasMatches(text, a));
  }).toList();
}

/// Norwegian yellow-rule text, e.g. 'MULIG RISIKO: produkter produsert før 22.01.2026'.
String? bovaerProducedBeforeTextNb(BovaerProcessorStatus e) {
  final d = e.producedBefore;
  if (d == null || e.appColor != 'yellow') return null;
  final p = d.split('-');
  if (p.length != 3) return null;
  return 'MULIG RISIKO (${e.company}): produkter produsert før ${p[2]}.${p[1]}.${p[0]} kan stamme fra melk fra kyr foret med Bovaer. Kilde: ${e.sources.first.url}';
}

const Map<String, int> _colorRank = {'red': 3, 'yellow': 2, 'green': 1, 'none': 0};

/// Picks the status to show for a brand/producer text. Prefers entries for
/// [country]; falls back to all countries (imports). When several entries
/// match, the most severe colour wins so we never under-report.
BovaerProcessorStatus? resolveBovaerProcessorStatus(String text, {String? country}) {
  var hits = findBovaerProcessorStatuses(text, country: country);
  if (hits.isEmpty) hits = findBovaerProcessorStatuses(text);
  if (hits.isEmpty) return null;
  // A specific organic entry beats the generic brand entry.
  final organic = hits.where((e) => e.status == 'ikke_tillatt').toList();
  if (organic.isNotEmpty && hits.any((e) => e.id.endsWith('_okologisk'))) {
    return organic.first;
  }
  hits.sort((a, b) => (_colorRank[b.appColor] ?? 0).compareTo(_colorRank[a.appColor] ?? 0));
  return hits.first;
}

String _fmtDate(String iso) {
  final p = iso.split('-');
  return p.length == 3 ? '${p[2]}.${p[1]}.${p[0]}' : iso;
}

/// User-facing text: colour headline, reason, date rule, source and the
/// general explanation. [shopCountry] adds an oval-stamp hint for imports.
String bovaerStatusText(BovaerProcessorStatus e, {required bool norwegian, String? shopCountry}) {
  final src = e.sources.first;
  final headline = switch (e.appColor) {
    'red' => norwegian ? 'HØY RISIKO' : 'HIGH RISK',
    'yellow' => norwegian ? 'MULIG RISIKO' : 'POSSIBLE RISK',
    'green' => norwegian ? 'LAV RISIKO' : 'LOW RISK',
    _ => norwegian ? 'UKJENT' : 'UNKNOWN',
  };
  final b = StringBuffer('$headline (${e.company}, ${e.country}): ${e.noteNb}');
  if (e.producedBefore != null && e.appColor == 'yellow') {
    final d = _fmtDate(e.producedBefore!);
    b.write(norwegian
        ? ' Regel: gjelder produkter produsert før $d.'
        : ' Rule: applies to products made before $d.');
  }
  if (shopCountry != null && e.country != shopCountry.toUpperCase()) {
    b.write(norwegian
        ? ' Gjelder melk fra ${e.country} – sjekk landkoden i det ovale stempelet.'
        : ' Applies to milk from ${e.country} – check the country code in the oval stamp.');
  }
  b.write(norwegian
      ? ' Kilde: ${src.url} (${src.date}).'
      : ' Source: ${src.url} (${src.date}).');
  b.write(' ');
  b.write(norwegian ? bovaerExplanationNb : bovaerExplanationEn);
  return b.toString();
}
