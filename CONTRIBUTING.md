# Contributing

Thanks for helping. The most valuable contributions are reports of outages
that were missed or wrongly matched: the operators write the affected
houses as free text, and every new phrasing becomes a test case. Please
attach the diagnostics and the operator's exact wording to such reports.

Questions about setting it up, and ideas, are best asked in
[Discussions](https://github.com/maciejparol/ha-poland-power-outages/discussions), so that issues stay for bugs. Everyone taking part
follows the [code of conduct](CODE_OF_CONDUCT.md).

## Setup

The tools are pinned in [`mise.toml`](mise.toml), [`.python-version`](.python-version)
and [`.nvmrc`](.nvmrc). With [mise](https://mise.jdx.dev):

```sh
mise install       # Python, Node, uv and pnpm
mise run setup     # dependencies and the pre-commit hook
```

Without mise, install [uv](https://docs.astral.sh/uv/) and
[pnpm](https://pnpm.io/) and run the commands of the `setup` task in
`mise.toml`.

Or skip the setup: open the repository in VS Code and choose **Reopen in
Container**, or create a GitHub Codespace. The
[development container](.devcontainer/devcontainer.json) installs the same
tools, the editor extensions and Docker, so `mise run dev` works inside it.

Before a larger change, read [the architecture](docs/architecture.md): how
an update flows, how matching and regions work, and why.

## Everyday tasks

| Task | |
| --- | --- |
| `mise run check` | Everything CI checks: lint, types and both test suites. |
| `mise run lint` | All pre-commit hooks on the whole repository. |
| `mise run test` | Python and card tests. `test:python` and `test:frontend` run one. |
| `mise run test:docker` | Both test suites in containers, nothing installed locally. |
| `mise run fuzz` | Fuzz the readers of every operator's entries and texts, and of house numbers, for a minute each (`FUZZ_SECONDS`). Crashes land in `.fuzz/`. |
| `mise run live-check` | Ask every operator's service, and GUGiK's, whether it still answers as the integration expects. `--only gugik` asks just that one, e.g. from cron on a home connection: GUGiK does not answer GitHub's runners. |
| `mise run corpus:record` | Keep what every operator publishes now in `.corpus/`, a [corpus of real outages](#a-corpus-of-real-outages). |
| `mise run corpus:evaluate` | Check that the corpus's outages match the addresses they name. |
| `mise run dev` | Home Assistant with the integration at http://localhost:8123, with two public offices for every operator. |
| `mise run dev:seed` | Add the public offices again, to an instance already running. |
| `mise run dev:restart` | Load changed Python code or a new card build. |
| `mise run build` / `watch` | Bundle the card once, or on every change. |
| `mise run translations` | Regenerate the translation files. |
| `mise run docs` | The documentation site at http://localhost:8000, rebuilt on every change. |

`mise tasks` lists them all.

## Trying it in Home Assistant

`mise run dev` builds the card and starts Home Assistant in Docker with
`custom_components/` and the blueprint mounted, and its configuration in
`.devhome/` (ignored by git). Set `HA_PORT` for another port. The
container is created anew each time, so it always uses the current
`.devhome/`, also after you delete it to start over.

It then adds public offices through the config flow, as `dev/seed.py`
lists them, for every operator that watches fewer than two places: the
integration talks to the live services of the operators and of GUGiK, and
your own address would end up in logs, issues and screenshots. Offices
already added are left alone, and `mise run dev:seed` adds them again after
you remove one. It also adds the dashboard *Wyłączenia prądu*, built by the
card's strategy, and ends with the addresses of Home Assistant and the
dashboard and whom to log in as.

- A fresh `.devhome/` is onboarded on the way, with the owner `dev` and the
  password you type when the terminal asks (or `HA_PASSWORD`); it is not
  stored.
- An instance you onboarded yourself needs a long-lived access token from
  your profile page, once: `HA_TOKEN=<token> mise run dev:seed`. It is kept
  in `.devhome/.seed-token`.

For card work, run `mise run watch` next to it and `mise run dev:restart`
after a change: the card's URL carries a hash of its content, so browsers
pick up the new build without clearing their cache.

## A corpus of real outages

The tests read invented places. How the integration fares with what the
operators really publish is measured on a corpus of their outages, kept in
`.corpus/`, which git ignores: it holds real place names.

- `mise run corpus:record` adds what every operator publishes now: the
  whole lists of PGE, Energa and Stoen, every district of Enea and a sample
  of TAURON's counties. It keeps only what is new, so the corpus grows with
  every run; run it now and then.
- `mise run corpus:evaluate` takes the addresses outages name, 50 per
  operator (`--per-operator 200` for more): those the operator lists, or
  those picked out of its text. Each is looked up with GUGiK's geocoder, as
  the config flow would, and the outage must match it as `address`. The
  table is printed; `.corpus/report.md` lists every address that did not
  match so, with the outage's text, and what changed since the run before,
  and the streets named with a number first, such as *7 Dywizjonu*, that
  texts written by hand would misread. Run it before and after changing how
  outages are matched.
- The fuzzers start from the corpus's texts too, where there is one.

A missed address found there becomes a test case with invented names, as
any other.

## Project layout

| Path | |
| --- | --- |
| `custom_components/poland_power_outages/` | The integration. `models`, `house_numbers`, `matching`, `handwritten`, `geocoding`, `plots` and everything in `operators/` do not depend on Home Assistant. |
| `custom_components/poland_power_outages/operators/` | One package per distribution system operator: its client and how its publications are read. |
| `custom_components/poland_power_outages/www/` | The built card, made by `mise run build`. Not committed. |
| `frontend/` | The card and dashboard strategy: TypeScript, Lit, esbuild, vitest. |
| `blueprints/` | The notifications blueprint. |
| `scripts/translations.py` | The source of `strings.json` and `translations/`. |
| `scripts/corpus.py` | The corpus of real outages: recording it and checking how its outages are matched. |
| `tests/` | Integration tests, with anonymized recordings of each operator's service and of the geocoder in `fixtures/`, a folder each. Tests of one operator are named `test_<operator>_*.py`. |
| `docs/` | The documentation site, in Polish (`page.md`) and English (`page.en.md`), [the architecture](docs/architecture.md) and the images. |
| `tools/collector/` | A standalone recorder of PGE Dystrybucja's feed, for studying how outages evolve. |

## Conventions

- Code, identifiers, comments and commit messages are in English; Polish
  belongs in `scripts/translations.py` and the card's `localize.ts`.
- Change user-facing text in `scripts/translations.py`, then run
  `mise run translations`. The pre-commit hook rejects stale files.
- A change users notice is described in the README, its Polish
  translation `README.pl.md` and the documentation site, in both languages.
  The site is published from `main` by the Docs workflow.
- The card is built, not committed: `mise run setup`, `mise run build` and
  `mise run dev` build it locally, and the release workflow builds it into
  the zip that HACS installs.
- New functionality and every fix come with tests in the automated suites.
  A new house number phrasing gets a case in `tests/test_house_numbers.py`;
  a matching rule gets one in the operator's tests, e.g.
  `tests/test_pge_matching.py`.
- Commit messages: a short imperative subject, a body that explains why.

## Pull requests

1. Branch from `main`, with a prefix for the kind of change: `feat/`,
   `fix/`, `docs/`, `chore/` (or `ci/`, `build/`, `refactor/`, `test/`), or
   `breaking/`. The prefix labels the pull request, which places it in the
   release notes and sets the next version. Labels can also be set by hand.
2. `mise run check` passes.
3. Describe what changes for users, and how you tested it.

Pull requests are also labelled by area from the files they change. A pull
request from a fork is labelled by the maintainer instead. All labels are
defined in [`.github/labels.yml`](.github/labels.yml).

CI runs the pre-commit hooks (ruff, mypy, eslint, prettier, tsc, zizmor and
more), both test suites, hassfest and the HACS validation.
Every CI job starts with StepSecurity's Harden-Runner, which records the
network connections the job makes (audit mode), to spot an unexpected one.

## Releasing

After every merge to `main`, the *Release draft* workflow updates a draft of
the next release:

- the notes, grouped by the kind labels of the merged pull requests;
- the version: `breaking-change` bumps the major version, `enhancement` the
  minor one, anything else the patch;
- `poland_power_outages.zip`, which HACS installs, built from that commit
  with the version in its manifest and signed build provenance; in the
  repository the manifest says `0.0.0-dev`, so a local Home Assistant and
  its card show that they run unreleased code;
- `poland_power_outages.spdx.json`, the software bill of materials of the
  zip: the card's production dependencies, as the integration has none.

To release, open the draft under **Releases**, review the notes and publish
it; the tag is created then. Published releases are immutable. For another
version than the labels give, run the workflow by hand with that version:
**Actions → Release draft → Run workflow**.

## Maintainers and access

The project has one maintainer, [@maciejparol](https://github.com/maciejparol),
the only person with write access to the repository, its settings and its
releases. The maintainer reviews and merges pull requests, publishes
releases and handles vulnerability reports ([SECURITY.md](SECURITY.md)).

Write access is granted only to a contributor whose earlier contributions
the maintainer has reviewed, and only after the maintainer reviews the
request; anyone granted it is listed here.

## Dependencies

The integration has no runtime requirements: it uses only what Home
Assistant ships, and installing it downloads nothing else. The card bundles
its few production dependencies. Development tools are pinned in
[`mise.toml`](mise.toml), [`.python-version`](.python-version) and
[`.nvmrc`](.nvmrc); Python packages are locked in [`uv.lock`](uv.lock) and
the card's in [`frontend/pnpm-lock.yaml`](frontend/pnpm-lock.yaml).

A new dependency needs a reason that a few lines of code cannot give, and an
OSI-approved license. Dependabot proposes updates of every ecosystem weekly,
a week after their release, and CI checks each update like any other change.
