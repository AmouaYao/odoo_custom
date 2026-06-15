/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { BarcodeReader } from "@point_of_sale/app/barcode/barcode_reader";
import { patch } from "@web/core/utils/patch";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";

patch(BarcodeReader.prototype, {
    async scan() {
        const barcode = this.barcode;
        // On vérifie si le code commence par notre préfixe "C"
        if (barcode && barcode.startsWith('C')) {
            try {
                // On appelle le serveur pour récupérer les produits du conteneur
                const containerData = await this.orm.call(
                    'pos.container',
                    'get_container_products',
                    [barcode]
                );

                if (containerData) {
                    const order = this.pos.get_order();
                    // On ajoute chaque produit au panier de la caisse
                    for (const line of containerData.lines) {
                        const product = this.pos.db.get_product_by_id(line.product_id);
                        if (product) {
                            await order.add_product(product, { quantity: line.qty });
                        }
                    }
                    // On marque le conteneur comme "scanné" pour éviter le double usage
                    await this.orm.write('pos.container', [containerData.id], { state: 'scanned' });
                } else {
                    this.dialog.add(AlertDialog, { title: _t("Erreur"), body: _t("Conteneur introuvable ou déjà utilisé.") });
                }
            } catch (error) {
                console.error("Erreur lors du scan du conteneur", error);
            }
            return; // On arrête ici pour ne pas chercher le produit "Cxxx"
        }
        // Sinon, on laisse Odoo faire son travail normal
        return super.scan(...arguments);
    }
});
