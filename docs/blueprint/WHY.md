# Why this blueprint, and not a capable agent plus the Home Assistant docs

A fair question, and it got sharper in late 2026: the Home Assistant developer documentation is now published in a
form built for language models, and an agent like Claude or Codex can read all of it. So why start from a template at
all?

The short answer: reading the documentation gives an agent **knowledge**. It does not give it **constraints**, a
decided architecture, or anything that fails when it gets something wrong. That is what this repository is.

This is not a claim that agents write bad integrations. A capable agent writes better ones than many people do by
hand. The case is about time and consistency. A result looks finished on the first day, and its flaws show when the
integration grows or has to be maintained for years; a base laid in one session is often too rigid by the tenth. And
every session solves the same problem again, slightly differently, which is what a user notices as an inconsistent
integration.

This document is blueprint-only. It argues the template's own case, so it is written for whoever maintains or
evaluates the blueprint — not for the integration built from it. `initialize.sh` deletes it.

## What changed in late 2026

The facts the rest of this document rests on.

- **Home Assistant Core is closed to new integrations.** From the developer blog on 2026-12-01: "Starting today, we
  are no longer accepting new integrations into Home Assistant Core", and "New integrations only come into Core
  through our own curation." The reason given is volume: "The simple truth is we can't keep up." Core still gains
  integrations, but the 2026.12 release post says they are "hand-picked and curated by us".
  ([developer blog](https://contributors.home-assistant.io/blog/2026/12/01/new-integrations-go-to-the-marketplace/))
- **The Marketplace is where integrations now live, and it is growing far faster than Core ever did.** It has been
  built into Home Assistant since 2026.11, and each release post reports how many community integrations were added
  since the previous one.
  ([release post](https://www.home-assistant.io/blog/2026/12/02/release-202612/))
- **The Integration Quality Scale does not grade custom integrations.** Its rules are grouped in four tiers —
  Bronze, Silver, Gold and Platinum — each including the rules of the tiers below it
  ([rules index](https://contributors.home-assistant.io/core/quality-scale/rules/)). A Core integration records its
  status per rule in `quality_scale.yaml`, which hassfest validates
  ([the file](https://contributors.home-assistant.io/core/quality-scale/quality-scale-file/)). For a custom
  integration there is no tier at all: "The integration quality scale has no tiers for custom integrations, but its
  rules are still a good guide."
  ([Marketplace guide](https://contributors.home-assistant.io/marketplace/guides/integrations/))

Put together: the path that used to discipline a custom integration — build it, polish it, submit it to Core — is
gone. A custom integration is the destination now, and nobody grades it.

## What the Marketplace actually checks

It is worth being precise, because "it passed the Marketplace checks" sounds like a quality statement and is not one.

| Gate                             | What it checks                                                                            |
| -------------------------------- | ----------------------------------------------------------------------------------------- |
| `hacs/action` on every push      | A set of skippable checks on repository structure, releases and metadata                  |
| hassfest                         | Required for integrations: the manifest, translations and `services.yaml` are well formed |
| The Marketplace, at install time | Domain format, who owns the domain, the minimum Home Assistant version, download size     |
| Catalog review (`hacs/default`)  | Automated checks including brands, manifest, releases and lint                            |

([validation reference](https://contributors.home-assistant.io/marketplace/reference/validation/),
[catalog guide](https://contributors.home-assistant.io/marketplace/guides/catalog/))

Every one of these answers "can this be installed". None of them reads `quality_scale.yaml`, and none asks whether the
coordinator is sound, whether the unique IDs survive a firmware change, or whether a failed poll makes entities
unavailable at the right moment. The quality bar for a custom integration is whatever its author imposes on
themselves.

That is the gap this blueprint fills, and it is the only claim it needs to make.

## Why documentation is not the same as constraints

An agent can read the developer docs — [`llms.txt`](https://contributors.home-assistant.io/llms.txt) indexes a
Markdown copy of every page, with per-area `llms.txt` and `llms-full.txt` files. That is genuinely useful, and this
repository points agents at it rather than duplicating it. What it does not supply:

**A decided architecture.** The docs describe the available APIs; they do not choose. This repository has already
chosen: entities read `coordinator.data` and never reach past it, the package list is fixed, one entity class per
file, service actions register in `async_setup()`. An agent handed a blank repository and good documentation invents a
structure per session, and two sessions invent two.

**Gates that fail.** Documentation advises; `script/lint`, `script/type-check`, `script/hassfest`, `script/test` and
`script/architecture-check` exit non-zero. `script/architecture-check` rejects a hardcoded `name=` on an entity
description, a `device_trigger.py`, an unscoped `async_get_device()` — three things the docs mention somewhere and an
agent forgets under pressure.

**Rules that arrive at the moment of editing.** The files under `.agents/instructions/` load when an agent reads the
file they govern, not when someone remembers to look them up. A rule nobody reads is worth nothing, and the reliable
moment to deliver one is the moment the file is opened.

**Deprecation facts checked against the installed source, not against a blog post.** The docs follow Home Assistant's
development branch and can be ahead of the pinned version, so the installed source decides what the code may use —
that is a rule here, with a procedure behind it.

What that looks like in practice: in 2026.12.0b2, `homeassistant/helpers/typing.py` no longer had `UndefinedType` as a
class at runtime. The released 2026.12.0 carries a `_UndefinedTypeMeta` whose `__instancecheck__` keeps
`isinstance(x, UndefinedType)` working, and its `DeprecatedAlias` names 2027.12 as the removal. What a beta or a post
about it says can be out of date by the release; the installed source is what the code runs against.

**A price tag on decisions that are expensive to reverse.** The docs explain what a unique ID is. They do not say that
choosing an IP address for one costs every user a registry migration later, that changing the shape of `entry.data`
needs `async_migrate_entry` and a `VERSION` bump, or that renaming an entity ID breaks automations the author cannot
see. The warn-first list in `AGENTS.md` and the decision records in `docs/development/decisions/` exist because those
costs are invisible at the moment the choice is made, and they surface when the integration is extended or maintained,
not in the first prototype.

## The part the agent cannot bring with it

The argument above is about knowledge against constraints, and it is incomplete, because a gate can only fail if the
tool behind it exists — in the same version, in whatever place the work happens. That is the other half of this
repository, and it is the half a prompt cannot supply.

- **One pinned toolchain everywhere.** `mise.toml` fixes Python and every command-line tool the scripts use, and the
  same pins apply in the dev container, in CI, on a maintainer's machine and in an agent's cloud session. A finding
  that appears in one of those appears in all of them, which is what makes a gate worth arguing with.
- **Every gate is one command, and the command sets itself up.** Each `script/*` applies the tool environment itself
  rather than expecting the caller to have it, so "run the checks" is a few commands (lint, type-check, hassfest, test) an agent can be told once instead
  of a setup an agent has to reconstruct per session.
- **A running Home Assistant the agent can read.** `script/ha` reports config entries, entity states, diagnostics and
  the log, and walks a config flow, from the terminal. Without it an agent has to ask the developer to open the UI
  and read a value back — the slowest possible loop, and the one where a misremembered answer silently becomes a
  wrong fix.
- **Several Home Assistant versions side by side.** `script/ha-env` switches between the minimum the project
  promises, the latest release, the current beta and a pinned one, each with its own Python, fixtures and state. "Does
  this still work on the version we claim to support" becomes a command rather than a guess.
- **A session that sets itself up unattended.** The session-start hook installs the agent plugins and runs the
  bootstrap in the background, and reports its progress in a file an agent can wait on. A cloud session or a fresh
  worktree is therefore productive without anybody configuring it.
- **The same result from any altitude.** Local in a desktop agent, a quick session in an agent's cloud, an editor with
  the dev container, Codespaces: each has a setup path here, and the gates are the same in all of them. Which one to use
  is the developer's choice per task, not a decision the project makes for them.
- **Rules where they belong, and room to extend them.** Saying where to land is often enough for an agent today, but
  what every session must do the same way belongs in rules and gates, not in a prompt written anew each time. They
  live on several levels: the developer's own skills, the project's under `.agents/skills/`, and the shared `haci-*`
  plugins. A project adds its own tools and hooks in files the template sync leaves alone, and an improvement that
  helps every project goes back into the blueprint. That only works with a structure that is not arbitrary.
- **Little to install by hand.** Python, `uv`, `shellcheck`, `jq` and the other tools come from `mise`, pinned and
  kept apart from whatever else the machine has, so a second computer, a new colleague or a fresh worktree needs
  little beyond Git, and `mise` for the pinned tools; the scripts fall back to what is on `PATH` where it is absent.
- **Caches that survive, and a way back.** The dev container keeps the Python environment and `uv`'s package cache in
  named volumes across rebuilds, and `script/setup/reset` starts the active Home Assistant environment over when its
  state has drifted. Both are the kind of thing nobody writes until the day it is missing.

None of this is exotic, and that is the point: it is the work somebody has to do once per project. Most of it is
mechanical — a script that does the same thing every time — and a script is what an agent session cannot replace.
Asked to build the same setup from scratch, a session builds a plausible one, a different one each time, and has
nothing to check its own output with until it is finished.

Most of it also stays invisible at first. It shows after months of work on the same integration, when a second person
joins, when a new or second computer has to be set up, or when a Home Assistant release changes something and the
question is whether the old version still works. By then the alternative is a setup that exists only in somebody's head
or in one chat transcript.

## Keeping what was decided, and what went wrong

A project needs a memory of why it looks the way it does, or the next session re-opens a decision that was closed and
reintroduces a bug that was fixed. Tests are one defence, and a poor one to rely on alone: a suite that covers every
regression grows until nobody runs it. The blueprint spreads the load across cheaper layers, each catching what it
can at the moment it is cheapest.

- **Decision records** have a place, an index an agent reads before a choice that is hard to reverse, and a procedure
  for superseding a record instead of editing it. What a decision obliges ends up as a short rule where the code is.
- **Static checks** — the linter, the type checker, hassfest and the architecture check — run in seconds, on every
  commit, and catch whole classes of regression that no test was written for.
- **Rules and skills reach the agent at the point of use**, when it opens a file or starts a kind of task, so a lesson
  from an earlier bug is in front of it before it repeats the mistake. A fixed bug is meant to leave a rule, a lint
  rule or a test behind, not only a patch.
- **Tests stay for behaviour**, which only a test can pin down.

The point is not to have an agent, but a Home Assistant development agent: one that starts from what is already known
about this domain. Most of it does not need to be rediscovered by every project, each running into the same mistakes
first.

## Steps that are easy to forget

Some steps are cheap, find something almost every time, and are skipped anyway because nothing forces them. The
blueprint makes them part of the routine.

- **A review by someone who did not write the change.** Before a push, the agent has its work read by a fresh agent
  with none of its reasoning, and on a risky change by an agent of another model family (`script/second-review`). A
  session that wrote the code reads it through its own intent and confirms itself.
- **A simplify pass.** Reuse of what the repository already has, dead weight, a simpler shape. In the maintainer's
  experience it finds something nearly every time, and it is the step a developer in a hurry leaves out first.
- **Release management.** Conventional commits checked on the pull request title, a release pull request, a changelog
  and release notes generated from them, and the release archive built the same way each time.
- **Other machines and other people.** The same pinned tools on macOS, Linux and, through WSL2, Windows, rulesets on
  `main`, and a template sync that carries blueprint improvements into the project instead of leaving each repository
  on the version it started from.

The procedures live in skills that ship with the project or from the shared plugins the repository pins, so they work
without anything from a developer's personal setup.

## What you still have to bring

Together, the constraints and the environment move the skill this needs from "can write a Home Assistant integration"
to "can read a diff and run the gates". That is a long way down, and still not nothing: the gates catch what a tool can
catch, and the diff is yours to review before anybody else installs it.

## Where this comes from

The blueprint was not designed first and tried afterwards. It was extracted from the maintainer's own published
integration, which has been developed with agents since April 2025 and had agent instructions in its repository within
the first week. The blueprint's first commit followed in November 2025. That is well before the Marketplace was built
into Home Assistant and before Core stopped accepting new integrations, so the rules, scripts and checks here are what
that work kept needing, not what seemed useful in advance. It grew across several generations of models and tools,
from a time when much more had to be done by hand. This claims the dates and the order, not how much of any code an
agent wrote.

## Will better agents make this unnecessary?

Partly. The knowledge half shrinks: which API is current, how a coordinator is cut, which pattern Core prefers. A
better model needs fewer of those rules, and a rule it no longer needs should be removed instead of kept. Some of what
is written here is fitted to today's models and will age.

The mechanical half does not shrink, because it is not about ability. The same pinned toolchain on every machine, gates
that fail, a running instance the agent can read, and the same result from every session are properties of the
environment. A more capable agent starts from them as well, and without them it is just as unable to prove its own
work, only faster.

## When this blueprint is the wrong answer

It is a real template with real weight: a dev container, a set of `script/` gates, several agent configurations, a release
pipeline, a weekly sync. That is not free.

- ⚠️ **For one sensor reading one REST field**, the blueprint is more structure than the problem has. A single
  `sensor.py` with a coordinator is the honest answer, and the Quality Scale rules that matter can be read directly.
- ⚠️ **For an integration that will never be published**, most of what this repository automates — the catalog gates,
  the brands, the release ZIP, the changelog — never gets used.
- ⚠️ **For someone who wants to learn how a Home Assistant integration works**, the template answers questions before
  they are asked. Reading Core's own integrations teaches more.

The blueprint earns its weight when an integration is meant to be installed by other people, kept for years, and
worked on with agents.

## What this blueprint does not claim

- It is **not** affiliated with or endorsed by Home Assistant, the Open Home Foundation, HACS or the Marketplace.
- It does **not** confer a Quality Scale tier. There is no tier for custom integrations; the scale is used here as a
  yardstick a project holds itself to.
- It does **not** make an integration good. It makes a class of mistakes harder and some of them impossible, which is
  a different and smaller claim.
- It does **not** license autonomous contributions to Open Home Foundation repositories. Their AI policy is explicit —
  "Autonomous agents are not allowed" — and [`AI_POLICY.md`](../../AI_POLICY.md) carries that through.
  ([AI policy](https://contributors.home-assistant.io/start/ai-policy/))

## Sources

Everything quoted above, in one place, so a future reader can check whether it still holds:

- [New integrations go to the Marketplace](https://contributors.home-assistant.io/blog/2026/12/01/new-integrations-go-to-the-marketplace/) — 2026-12-01
- [Home Assistant 2026.12 release notes](https://www.home-assistant.io/blog/2026/12/02/release-202612/) — 2026-12-02
- [Integration Quality Scale rules](https://contributors.home-assistant.io/core/quality-scale/rules/)
- [The `quality_scale.yaml` file](https://contributors.home-assistant.io/core/quality-scale/quality-scale-file/)
- [Marketplace: custom integrations](https://contributors.home-assistant.io/marketplace/guides/integrations/)
- [Marketplace: validation](https://contributors.home-assistant.io/marketplace/reference/validation/)
- [Marketplace: the catalog](https://contributors.home-assistant.io/marketplace/guides/catalog/)
- [Open Home Foundation AI policy](https://contributors.home-assistant.io/start/ai-policy/)
- [`llms.txt` for the developer documentation](https://contributors.home-assistant.io/llms.txt)
