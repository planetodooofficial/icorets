/** @odoo-module */

import { ProductCard } from "@point_of_sale/app/components/product_card/product_card";
import { usePos } from "@point_of_sale/app/hooks/pos_hook";
import { patch } from "@web/core/utils/patch";

patch(ProductCard.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
    },

    get rawAvailableStockQty() {
        return this.pos.getAvailableStock(this.props.product);
    },

    get showStockRibbon() {
        return (
            !this.props.isComboPopup &&
            this.pos.pickingType &&
            typeof this.rawAvailableStockQty === "number"
        );
    },

    get availableStockQty() {
        return this.env.utils.formatProductQty(this.rawAvailableStockQty ?? 0, false);
    },
});
