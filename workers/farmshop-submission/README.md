# Gårdsbutikk-innsendelser

Offentlig skjema på `gardsbutikker.html` og `okologiske-gardsbutikker.html` poster hit. Mønsteret er det samme som nyhets-workeren `matsjekk-news-submission`: CORS, honeypot, `humanCheck`, rate limit per IP, og GitHub-issue via hemmeligheten `GITHUB_TOKEN`.

Nyhets-workeren har ingen e-postbinding. Denne workeren sender derfor ikke e-post. Leveransen er en GitHub-issue i `Einars-Apps/Matsjekk`.

## Hemmelighet

| Navn | Type | Innhold |
| --- | --- | --- |
| `GITHUB_TOKEN` | Worker secret | GitHub-token med rett til å opprette issues i `Einars-Apps/Matsjekk` (`issues: write`). Samme hemmelighetsnavn som på `matsjekk-news-submission`. |

Ikke legg tokenet i repoet, i `wrangler.toml` eller i `[vars]`.

```bash
cd workers/farmshop-submission
npx wrangler secret put GITHUB_TOKEN
npx wrangler deploy
```

Ikke sett `SUBMISSION_DRY_RUN`. Den brukes bare av den lokale dev-serveren.

## Rute

Ingen eget domene. `matsjekk.com` ligger ikke i Cloudflare-sonen. Etter deploy svarer workeren på:

`https://matsjekk-farmshop-submission.matsjekk-apps.workers.dev/`

`POST /` med JSON. `OPTIONS` for CORS.

Tillatte origins: `https://matsjekk.com`, `https://www.matsjekk.com`, `https://einars-apps.github.io`, pluss localhost.

## Issue

- Forslag: tittel `[Suggestion] …`, label `submission`
- Feilrapport: tittel `[Report] …`, label `report`
- Brødteksten inneholder alltid `submitted_from: "public-form"` og `auto_process: "false"`

De labelene skal ikke lage commit til `main`. Se `.github/workflows/auto-moderate-submission.yml`.
