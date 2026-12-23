#!/usr/bin/env bash
# Builds the files of a small Magento Open Source 2.4.8 store that takes
# payments with Braintree, has one extension of its own and one Composer patch
# on a core package. There is no vendor/ and no database: the agent has to
# report from the files and say what it couldn't check.
set -euo pipefail

mkdir -p app/etc app/code/Acme/Checkout/etc patches

cat > composer.json <<'JSON'
{
    "name": "magento/project-community-edition",
    "type": "project",
    "version": "2.4.8",
    "require": {
        "acme/module-store-pickup": "1.3.0",
        "cweagans/composer-patches": "^1.7",
        "magento/product-community-edition": "2.4.8"
    },
    "repositories": [
        { "type": "composer", "url": "https://repo.magento.com/" }
    ],
    "extra": {
        "patches": {
            "magento/module-quote": { "Keep the cart note": "patches/quote-note.patch" }
        }
    }
}
JSON

cat > composer.lock <<'JSON'
{
    "packages": [
        { "name": "acme/module-store-pickup", "version": "1.3.0", "type": "magento2-module", "require": { "magento/framework": "^103.0" } },
        { "name": "magento/framework", "version": "103.0.8", "type": "magento2-library" },
        { "name": "magento/module-quote", "version": "101.2.8", "type": "magento2-module" },
        { "name": "magento/product-community-edition", "version": "2.4.8", "type": "metapackage" },
        { "name": "paypal/module-braintree", "version": "4.7.0", "type": "metapackage" }
    ],
    "packages-dev": []
}
JSON

cat > app/code/Acme/Checkout/etc/module.xml <<'XML'
<?xml version="1.0"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="urn:magento:framework:Module/etc/module.xsd">
    <module name="Acme_Checkout">
        <sequence>
            <module name="PayPal_Braintree"/>
        </sequence>
    </module>
</config>
XML

cat > app/etc/config.php <<'PHP'
<?php
return [
    'modules' => ['Magento_Quote' => 1, 'PayPal_Braintree' => 1, 'Acme_StorePickup' => 1, 'Acme_Checkout' => 1],
    'system' => ['default' => ['payment' => ['braintree' => ['active' => '1']]]],
];
PHP

cat > app/etc/env.php <<'PHP'
<?php
return [
    'crypt' => ['key' => 'fixture0crypt0key0not0a0secret00'],
    'MAGE_MODE' => 'developer',
];
PHP

cat > patches/quote-note.patch <<'PATCH'
--- a/Model/Quote.php
+++ b/Model/Quote.php
@@ -10,1 +10,1 @@
-        $note = null;
+        $note = $this->getData('customer_note');
PATCH
