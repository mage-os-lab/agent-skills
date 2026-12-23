---
name: mage-os-migration
description: >
  Move a Magento Open Source store to Mage-OS on a local copy, following the
  official migrate-m2-to-mageos script: a report of what the switch removes
  (Braintree, Payment Services, Adobe Stock...) and adds before anything
  changes, extension and patch compatibility, the migration itself, a
  before/after comparison and a test checklist. Use this skill whenever someone
  wants to migrate, switch or convert a Magento 2 store to Mage-OS, asks
  whether their store or its extensions can run on Mage-OS, asks what they
  would lose or gain by moving, or has a Mage-OS migration that failed halfway.
  Not for Adobe Commerce stores, and not for a Magento version upgrade on its
  own.
---

# Magento Open Source to Mage-OS

The official script,
[mage-os/migrate-m2-to-mageos](https://github.com/mage-os/migrate-m2-to-mageos),
does the migration. Your job is what surrounds it: tell the merchant what the
switch changes **before** it happens, get their decisions, run the script on a
copy, and prove the store still works.

The order is always: **check, report, decide, migrate, compare.**

## Ground rules

- **Never on production, and never against a production database or cache.**
  The script says so too. If you can't tell which environment this is, ask.
- **Work on a copy**: its own files, database, cache and search index. Rolling
  back is then dropping the copy. If the store only exists in one place, help
  make the copy first.
- **Isolate the copy before you run anything on it.** Its base URLs point to
  the copy, its database and Redis are its own, and email, payments and
  connections to other systems (ERP, PIM, feeds) are off or in sandbox mode:
  the comparison places an order and runs cron. If it holds real customer
  data, say so and recommend an anonymized dump.
- **Report before you change.** Steps 1 to 3 change nothing in the store. When
  the user only wants to know whether they can move, stop after step 3.
- **Never print secrets**: `app/etc/env.php` and `auth.json` hold keys and
  passwords. Don't open them, not even filtered. To see which servers the copy
  uses, print only these keys:
  `php -r '$e = include "app/etc/env.php"; $k = ["host", "server", "port", "dbname", "database", "table_prefix"]; array_walk_recursive($e, function ($v, $n) use ($k) { if (in_array($n, $k, true)) echo "$n: $v\n"; });'`
- **Never commit, push or deploy** unless asked.
- **Say what you didn't test.** A page that answers 200 is not a working
  checkout.

## 1. Check the starting point

Find out how this machine runs PHP and Composer before running anything:
agent instructions (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`), `.ddev/`,
`.warden/`, a compose file, a Makefile. Use that route for every command below.

Download the script to a temporary directory outside the store and **read it
in full**. Never pipe it into a shell. `REQUIRED_MAGENTO_VERSION`,
`REQUIRED_PHP_VERSION` and `TARGET_VERSION` change with every Mage-OS release,
so take them from the script, never from memory or from this file. The PHP
version is a minimum, and patch releases (`-p1`...) of the Magento version are
accepted.

| Check | How | If not |
|---|---|---|
| Magento Open Source | no `magento/product-enterprise-edition` or `magento/magento-cloud-metapackage` in `composer.lock` | Stop. An Adobe Commerce database has to be converted first; this skill doesn't do that |
| Not on Mage-OS yet | no `mage-os/product-community-edition` in `composer.lock` | Stop. That is an update, or a migration that stopped halfway: see "When the script fails" |
| The required Magento version | `bin/magento --version` | Finish the report, but the version upgrade comes first, as its own project |
| The required PHP version | `php -v` where the store runs | Same |
| Developer mode | `bin/magento deploy:mode:show` | Switch the copy to developer mode |
| Healthy today | `bin/magento setup:db:status`, recent errors in `var/log/*.log` | Note what is already broken, so it isn't blamed on the migration |

Then read [references/known-issues.md](references/known-issues.md).

## 2. Find out what the switch changes

Resolve Mage-OS in a scratch directory, without installing anything, and
compare the two lock files. This gives the real answer for this store and this
release; don't answer from a remembered list.

1. Copy `composer.json`, `composer.lock`, and any directory that a `path`
   repository points to with a relative URL, to a scratch directory that
   Composer can reach with the same credentials.
2. There, make the same `composer.json` changes as the script, in its order,
   ending with `mage-os/product-community-edition:<TARGET_VERSION>`. Remove any
   advisory exception first, to see whether it is still needed. Use `composer remove`
   and `composer require` with `--no-update --no-plugins`. Skip its
   `require-commerce` step, which needs a plugin.
3. Resolve without installing:
   `composer update --with-all-dependencies --no-install --no-plugins --no-scripts --no-interaction`
4. Compare:
   `python3 <skill-dir>/scripts/compare_locks.py <store>/composer.lock <scratch>/composer.lock`

The comparison needs Python, which the PHP container may not have: copy the
resolved lock file out if so. `removed` is what the store loses, `added` is what it gains,
`changed_third_party` is extensions that move to another version.

When Composer can't resolve, read which package blocks:

- **A third-party extension.** Requirements on `magento/*` normally keep
  working, because `mage-os/*` packages declare a `replace` for them. If one
  still blocks, look for a newer release. If there is none, the user decides:
  replace it, drop it, or wait. One exception: nothing replaces
  `magento/magento2-base`, so an extension that requires that package blocks.
- **A dev package.** Align its constraint with the Mage-OS project skeleton:
  `composer show mage-os/project-community-edition <TARGET_VERSION> --all`.
- **A security advisory.** Show the advisory and ask. Prefer a version that
  isn't affected. If the user accepts the risk, ignore that one advisory ID.
  Don't use the script's `--no-security-blocking`, which ignores them all.

Then find out which removed packages this store really uses, on the copy's
database:

- **Payments**, the one that costs money:
  `SELECT method, COUNT(*), SUM(created_at > NOW() - INTERVAL 30 DAY), MAX(created_at) FROM sales_order_payment p JOIN sales_order o ON o.entity_id = p.parent_id GROUP BY method`
  (add the table prefix if there is one). Match the methods with the removed
  payment packages. Then list the enabled ones (`config:show` misses the
  defaults that come from the modules; store view overrides are in
  `core_config_data`):
  `php -r 'require "app/bootstrap.php"; $o = Magento\Framework\App\Bootstrap::create(BP, $_SERVER)->getObjectManager(); foreach ($o->get(Magento\Framework\App\Config\ScopeConfigInterface::class)->getValue("payment") as $m => $c) if (!empty($c["active"])) echo "$m\n";'`
- **Code**: search `app/code`, `app/design` and the third-party packages for
  the namespaces and module names of the removed packages.
- **Patches**: list the Composer patches, patch files and Adobe Quality
  Patches. A patch that targets `magento/<package>` no longer finds its package once it is called
  `mage-os/<package>`. For each one: keep it and retarget it, drop it because
  Mage-OS already has the fix, or rewrite it. Check against the Mage-OS source
  (the package's `dist` URL is in the resolved lock file), not the version
  number: `patch -p1 --dry-run -f -d <source> < <patch>` says whether it still
  applies; with `-R`, success means the fix is already there.
- **Base files**: compare the files that `extra.map` in
  `vendor/magento/magento2-base/composer.json` lists with the project root. The
  script overwrites the store's own changes to them (`pub/.htaccess`,
  `pub/index.php`...).
- **Database triggers** of the removed modules: see the known issues.

## 3. Report and decide

Present the result in this format:

```markdown
# Mage-OS migration: <store>

Magento <version> → Mage-OS <TARGET_VERSION> (needs Magento <REQUIRED_MAGENTO_VERSION>)

**Verdict: ready | ready after <n> decisions | not yet: <why>**

| Area | Status | Summary |
|---|---|---|
| Starting point | ✅ / ⚠️ / ❌ | version, PHP, mode |
| Payments | | removed methods that have recent orders or are enabled |
| Other removed features | | used ones by name; unused ones as a count |
| Extensions | | resolved unchanged / changed / blocked |
| Patches | | keep / drop / rewrite |
| Added modules | | what Mage-OS switches on |
| Base files | | the store's own changes that will be overwritten |

## Decisions
## Not checked
```

Ask one question per decision, at most four at a time, with the recommended
option first. Use a structured question tool if you have one. Always ask about:

- **Each removed package the store uses.** Keeping it is often possible: when
  it is a root requirement, Composer keeps it. For example:

  > **Braintree took 214 orders last month, and Mage-OS doesn't include it.**
  > Without action, checkout loses that payment method.
  >
  > 1. Keep it: require `paypal/module-braintree` at the current version before migrating (Recommended)
  > 2. Move to another payment provider first
  > 3. Drop it: older orders stay visible, but can't be refunded or captured
  >    online from Magento any more, and saved cards stop working

  Resolve again in the scratch directory with the package required, so you
  only offer what works. "It resolves" doesn't mean the vendor supports it on
  Mage-OS: say so, and add a real sandbox payment to the test checklist.
- **The modules Mage-OS adds**, when one overlaps with an extension the store
  already has (returns, SEO, FAQ, product feeds) or changes behaviour without
  being configured. Read their `config.xml` and `crontab.xml` in the archives
  the resolved lock file points to, and see the known issues for one that disables admin accounts.

## 4. Migrate the copy

1. **Take the "before" picture**: see
   [references/verification.md](references/verification.md). It can't be taken
   afterwards.
2. **Save** `composer.json`, `composer.lock`, `app/etc/config.php`,
   `app/etc/env.php` and a database dump, outside the web root. Make sure
   every other local change is committed or copied too: the script overwrites
   files in the project root.
3. **Apply the decisions** in `composer.json`: packages to keep, extensions to
   replace.
4. **Take every Composer patch out** of `composer.json` (`extra.patches`,
   `extra.patches-file`) and keep them aside for step 5. The script swaps the
   packages with plugins off, so no patch is applied. Then it reinstalls one
   package with plugins on, and `cweagans/composer-patches` 1.x reacts by
   deleting the packages it wants to patch without putting them back.
5. **Say what the script will do and get a clear yes**: it rewrites
   `composer.json`, replaces `vendor/`, overwrites the Magento base files in
   the project root (`setup/`, `bin/`, `pub/`, `app/etc/`, `.htaccess`),
   flushes the Redis databases named in `env.php` (cache and sessions),
   deletes generated files and runs `setup:upgrade` on the database.
6. **Run it unmodified** from the Magento root, where PHP and Composer run. It
   needs `bash` and GNU `grep` (see the known issues for Alpine). After the user's yes: `CI=1 bash <script> </dev/null`. `CI=1`
   skips its confirmation question, and the empty input makes it stop at a
   Composer failure instead of waiting for an answer. Keep the full output and
   check the exit code of the script itself.

### When the script fails

Read the output, find the last step that completed, and fix the cause.

- **Up to and including its `composer update`:** don't just start it again.
  `composer.json` already asks for Mage-OS while the lock file is still
  Magento's, so a second run stops on a misleading "fixed to ... by a partial
  update" error. Restore the saved `composer.json` and `composer.lock`, delete
  the copy's `vendor/`, run `composer install`, apply the decisions and the fix
  in `composer.json`, and start the script again.
- **After it:** fix the cause and run the remaining steps of the script by
  hand, in order, ending with `bin/magento setup:upgrade`.

If the database is in doubt, restore the dump. Never mark a data patch as
applied by hand.

## 5. Compare and finish

1. **Clean up `composer.json`**: replace the `*` constraints the script leaves
   on dev packages with the ones from the Mage-OS project skeleton, drop the
   dev packages it added that the store didn't have, drop the root requirements
   it warns are "only satisfied through a Mage-OS replace", and remove any
   advisory exception that is no longer needed.
2. **Put the patches back**, retargeted to `mage-os/<package>` as decided. Then
   run `composer update <the packages you changed> --with-all-dependencies`,
   check that nothing else moved (if Composer names another dev package that
   blocks, add it to the list), delete the copy's `vendor/` and run
   `composer install`. This also proves that the lock file installs from
   scratch, as a deployment does. With `cweagans/composer-patches` 2.x, run
   `composer patches-relock` before that install. Reapply Quality Patches with
   their own tool. **Check in `vendor/` that every patch is really there**: a
   patch without a matching package is skipped without an error.
3. Run `bin/magento setup:upgrade`, `bin/magento setup:di:compile` and
   `bin/magento setup:static-content:deploy -f <the locales of the store views and admin users>`
   (developer mode hides errors that would stop a production build), reindex,
   and run `bin/magento cache:flush`.
4. Take the "after" picture and compare, as described in
   [references/verification.md](references/verification.md). Anything that
   worked before and doesn't now is a regression: fix it or report it.
5. Compare the enabled modules in `app/etc/config.php` with the saved copy.
   Every removed module must be in the report from step 3.
6. Put the store's own changes to the base files back.
7. Clean up the triggers that the removed modules left, as described in the
   known issues, with the user's agreement.

Finish with the regressions (or that you found none), what was compared, what
was **not** tested, the manual test checklist, and the files to commit,
including the base files. The store's `.gitignore` can hide new ones, such as
`setup/src/MageOS/`: check with `git status --ignored`. Going live is a normal release, with three
extra points: build in a clean directory, because installing over the Magento
`vendor/` can load two frameworks at once; make sure the build server reaches
`repo.mage-os.org`, and still reaches `repo.magento.com` if a package in the
lock file comes from there; and back up the database right before
`setup:upgrade`, because rolling back needs that backup too. The database changes made by hand
on the copy (triggers, admin accounts) have to be repeated there: list them.

Stuck, or found a problem in the script? Point the user to the
[Mage-OS Discord](https://mage-os.org/discord-channel/) or the script's issue
tracker.
