# Before and after

Run exactly the same checks before and after, on the same data. A failure that
was already there is not a regression, and only the "before" run can show that.

The checks themselves change the data (orders, cron). So dump the database
first, run the "before" checks, then restore that dump and empty the copy's
message queues before you migrate.

## Automatic

Save each result to a file, and compare the files with `diff`.

- **Pages**: status code, `<title>`, and no error text for the home page,
  login, account creation, cart, search with a word from the catalog, contact,
  the admin login, a page that doesn't exist, and a few categories, products
  and CMS pages from `url_rewrite`. Add the routes of the store's own modules.
- **GraphQL**: a product search and `storeConfig`.
- **Counts**: products, categories, CMS pages, customers, orders,
  `url_rewrite`, `core_config_data`.
- **An order**: guest cart, address, shipping method, offline payment method,
  place order. Read `user_errors` too: a cart mutation can fail with HTTP 200.
  Make sure it works before you migrate: a store can need more steps, such as
  choosing a pickup store first.
- **Background**: `cron:run` twice, then `cron_schedule` rows with status
  `error`; `indexer:status`; each queue consumer of the store's own modules
  starts (`timeout 15 bin/magento queue:consumers:start <name>`; it waits for
  messages, so being stopped by the timeout is the good result).
- **Logs**: new `CRITICAL` and `ERROR` lines in `var/log`, counted from the
  file size noted before the run.
- **Tests**: the unit tests of the store's own modules.

When something differs, find out whether the migration caused it before fixing
it. When in doubt, repeat the same call on the original version.

## By hand

Give the user this checklist, adapted to the store:

- [ ] Checkout in a browser with every payment method, in sandbox mode
- [ ] Refund and invoice an older order, including one paid with a removed method
- [ ] Log in to the admin, edit a product, a CMS page and a cart price rule
- [ ] Theme: menu, layered navigation, product page, mobile. With Hyvä, also
      the pages of the modules Mage-OS adds
- [ ] Every connection with another system: ERP, PIM, shipping, email, feeds
- [ ] The admin pages of the modules Mage-OS adds: use them, configure them or
      disable them
