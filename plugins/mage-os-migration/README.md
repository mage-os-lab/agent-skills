# Mage-OS migration

Move a Magento Open Source store to Mage-OS, on a local copy, and know what
changes before it changes.

```
/plugin install mage-os-migration@mage-os
```

The migration itself is done by the official script,
[migrate-m2-to-mageos](https://github.com/mage-os/migrate-m2-to-mageos). This
skill doesn't replace or copy it: it reads the current version of the script
every time, and takes care of what comes before and after.

## What it does

You ask something like *"can we move this store to Mage-OS?"*, and the agent:

1. **Checks** the starting point: edition, Magento and PHP version, mode.
2. **Reports what the switch changes.** It resolves Mage-OS in a scratch
   directory and compares the lock files: modules that disappear, modules that
   are added, extensions that change or block, patches to review. It then looks
   up which removed modules the store really uses.
3. **Asks for your decisions**, each with a recommended answer. For example,
   Mage-OS doesn't include Braintree: keep it, replace it or drop it?
4. **Migrates the copy** with the official script, after a clear yes.
5. **Compares** pages, GraphQL, an order, crons, logs and tests with the
   situation before, and gives you a checklist for what needs a human.

Only want to know whether you can move? Ask for the report; nothing changes.

## What it doesn't do

- **Run on production.** It works on a copy. Going live is a normal release
  through your own deployment.
- **Convert Adobe Commerce.** Its database needs a conversion first.
- **Upgrade Magento.** The script requires a specific Magento version. The
  skill tells you which one, and stops there if you aren't on it yet.
- **Promise that everything works.** It says what it compared and what it
  didn't test.

## Example prompts

- *"Can we move this store to Mage-OS? Don't change anything."*
- *"What do we lose if we switch from Magento to Mage-OS?"*
- *"Migrate this local copy to Mage-OS and check that nothing broke."*

## Requirements

- A local copy of the store with its own database, cache and search engine
- PHP and Composer in whatever form your machine has them (DDEV, Warden,
  Docker Compose, a Makefile, or on the host), `bash` and `python3`
- Composer credentials for the repositories the store uses

## Installation

### Claude Code

```
/plugin marketplace add mage-os-lab/agent-skills
/plugin install mage-os-migration@mage-os
```

### Codex, Gemini CLI, Cursor, GitHub Copilot, OpenCode

```bash
npx skills add https://github.com/mage-os-lab/agent-skills/tree/main/plugins/mage-os-migration/skills/mage-os-migration -g
```

Or copy the skill folder to `~/.agents/skills/`, or to `.agents/skills/` in a
single project. It isn't useful on Claude.ai: it needs a local store.

## Tests and evals

The only script is `compare_locks.py`, which reads two files. Its test needs
nothing but Python:

```bash
python3 -m unittest discover plugins/mage-os-migration/tests
```

`evals/` runs the skill against a small fake store that uses Braintree:

```bash
claude plugin eval plugins/mage-os-migration --scaffold --allow-tools Edit Write
```

## Community

Did you hit a problem that isn't in
[known-issues.md](skills/mage-os-migration/references/known-issues.md)? Open a
pull request, or ask in the
[Mage-OS Discord](https://mage-os.org/discord-channel/).
