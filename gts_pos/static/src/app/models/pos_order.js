/** @odoo-module */

import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { patch } from "@web/core/utils/patch";

patch(PosOrder.prototype, {
    setup(vals) {
        super.setup(...arguments);
        // Enable Invoice by default for all new draft POS orders (sales and returns)
        if (vals.to_invoice === undefined && !this.finalized) {
            this.to_invoice = true;
        }
    },
});
