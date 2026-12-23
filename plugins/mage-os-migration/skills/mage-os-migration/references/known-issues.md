# Known issues

Problems seen during real migrations, with the versions they were seen on.
They get fixed over time: check that one still applies before acting on it,
and open a pull request when it doesn't.

| Seen on | Symptom | Cause | What to do |
|---|---|---|---|
| Magento 2.4.9 → Mage-OS 4.2.0 | A payment method is gone after the migration, without a warning | Mage-OS doesn't include `paypal/module-braintree` or `magento/payment-services`; the script doesn't mention it | Require the package in `composer.json` before migrating. Braintree 4.8.0 installs and compiles on 4.2.0 and Payment Services 2.17.1 resolves; no payment was tested with either |
| Magento 2.4.9 → Mage-OS 4.2.0 | Tables such as `braintree_transaction_details` are still there | `setup:upgrade` leaves the tables of removed modules | Leave them. They can hold payment history. Their triggers are another matter: see the next line |
| Magento 2.4.9 → Mage-OS 4.2.0 | Every order or store change still writes to `*_data_exporter_cl` tables that nothing reads. If someone deletes those tables, saving an order fails with `Table ... doesn't exist` | The removed data exporter modules leave their triggers on `sales_order`, `store` and others. `indexer:set-mode realtime` can't remove them beforehand: those modules force their indexers to stay on schedule | See "Orphan triggers" below |
| Magento 2.4.9 → Mage-OS 4.2.0 | `Redis extension not available, skipping flush` | The script flushes Redis through the PHP `redis` extension | Run `bin/magento cache:flush` after the script. It is needed anyway when the page cache is on the same server as the default cache: the script then skips it. Don't use `FLUSHALL`, the server may be shared |
| Magento 2.4.9 → Mage-OS 4.2.0 | PHPUnit or PHPStan jumps a major version | The script sets dev constraints to `*` | Restore the constraints from the Mage-OS project skeleton |
| Mage-OS 4.2.0 | Admin users can't log in the day after going live | The added `Aligent_Pci4Compatibility` disables, every night at 1:30, each admin account without a login in the last 90 days (PCI DSS 8.2.6) | Before going live, list those accounts (`admin_user`: `is_active`, `logdate`, `created`) and let the user decide: log in first, or disable the module |
| Any, with `cweagans/composer-patches` 1.x | A patched package is missing from `vendor/` after the script | Its `composer reinstall` runs with plugins on, and the patch plugin removes what it wants to patch | Take the patches out before the script. Already happened: `composer install` puts the packages back, then run `setup:upgrade` again |
| Any, with `cweagans/composer-patches` 2.x | Patches are not applied, without an error | The packages were installed with plugins off | `composer patches-relock`, then `composer patches-repatch` |
| Alpine images | `bash: not found`, or `Magento packages already removed, skipping` although they are in `composer.json` | The script needs `bash`. With BusyBox `grep`, its `package_exists` check fails at random (`grep -q` closes the pipe early under `pipefail`) | Install both in the container of the copy before running it: `apk add bash grep`. Already happened: remove the `magento/*` packages it should have removed, in step 5 |
| Magento 2.4.9 on Alpine | Every `bin/magento` command fails with `Undefined constant ... GLOB_BRACE` | [magento2#41066](https://github.com/magento/magento2/issues/41066) | Apply the core fix. Mage-OS [already has it](https://github.com/mage-os/mageos-magento2/pull/288), so it is only needed until the switch |
| Magento 2.4.9 | Composer refuses to install because of `PKSA-b567-hr8h-6y87` | Magento 2.4.9 requires `predis/predis ^2.0`, and no 2.x release has the fix. Mage-OS 4.2.0 uses 3.x | With the user's agreement, ignore that single advisory during the 2.4.9 step. Mage-OS doesn't need the exception |
| Any, behind Varnish | Every page returns 503 after restarting containers | Varnish still points at the old backend address | Restart Varnish, then test again before looking for a regression |

## Orphan triggers

List the triggers that write to a change log no indexer uses any more:

```sql
SELECT TRIGGER_NAME, EVENT_OBJECT_TABLE, ACTION_STATEMENT
FROM information_schema.TRIGGERS
WHERE TRIGGER_SCHEMA = DATABASE() AND ACTION_STATEMENT LIKE '%data_exporter_cl%';
```

Read each `ACTION_STATEMENT`. When all it does is write to those tables, drop
the trigger with `DROP TRIGGER`. When it also feeds a change log that is still
in use, leave it and tell the user. Then place an order again.
