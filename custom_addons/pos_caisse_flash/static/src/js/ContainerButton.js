/** @odoo-module **/
import { _t } from "@web/core/l10n/translation";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { useService } from "@web/core/utils/hooks";
import { Component } from "@odoo/owl";
import { TextInputPopup } from "@point_of_sale/app/utils/input_popups/text_input_popup";
import { ErrorPopup } from "@point_of_sale/app/errors/popups/error_popup";

export class ContainerButton extends Component {
    static template = "pos_caisse_flash.ContainerButton";

    setup() {
        this.pos = useService("pos");
        this.popup = useService("popup");
        this.orm = useService("orm");
    }

    async onClick() {
        // Nouvelle syntaxe Odoo 17 pour demander une saisie texte
        const { confirmed, payload: code } = await this.popup.add(TextInputPopup, {
            title: _t("Saisir le Code Panier"),
            body: _t("Entrez la référence (ex: C123456)"),
        });

        if (confirmed && code) {
            try {
                const result = await this.orm.call(
                    "pos.container", 
                    "get_container_products", 
                    [code]
                );
                
                if (result && result.lines.length > 0) {
                    const order = this.pos.get_order();
                    for (let line of result.lines) {
                        const product = this.pos.db.get_product_by_id(line.product_id);
                        if (product) {
                            order.add_product(product, { quantity: line.qty });
                        }
                    }
                } else {
                    this.popup.add(ErrorPopup, {
                        title: _t("Panier introuvable"),
                        body: _t("Le code saisi est invalide ou le panier n'est pas validé."),
                    });
                }
            } catch (error) {
                this.popup.add(ErrorPopup, {
                    title: _t("Erreur Serveur"),
                    body: _t("Impossible de récupérer les données du panier."),
                });
            }
        }
    }
}

ProductScreen.addControlButton({
    component: ContainerButton,
    condition: () => true,
});
