/** @odoo-module */

import { PosStore } from "@point_of_sale/app/services/pos_store";
import { patch } from "@web/core/utils/patch";

patch(PosStore.prototype, {
    createNewOrder(data = {}) {
        const order = super.createNewOrder(...arguments);
        // Invoice is ticked by default on every new order (sales and returns)
        if (data.to_invoice === undefined && order && !order.finalized) {
            order.setToInvoice(true);
        }
        return order;
    },

    async processServerData() {
        await super.processServerData(...arguments);
        this.sourceStockByTmpl = {};
        for (const tmpl of this.models["product.template"].getAll()) {
            if (typeof tmpl._pos_available_qty === "number") {
                this.sourceStockByTmpl[tmpl.id] = tmpl._pos_available_qty;
            }
        }
    },

    getAvailableStock(product) {
        if (!product) {
            return 0;
        }
        if (this.sourceStockByTmpl && product.id in this.sourceStockByTmpl) {
            return this.sourceStockByTmpl[product.id];
        }
        return product._pos_available_qty ?? 0;
    },

    get productsToDisplay() {
        const products = super.productsToDisplay;
        if (!this.pickingType) {
            return products;
        }
        return products.filter((p) => this.getAvailableStock(p) > 0);
    },

    async refreshPosSourceStock(productTmplIds = null) {
        if (!this.config?.id || !this.pickingType || this.data?.network?.offline) {
            return;
        }
        try {
            const stockMap = await this.data.call(
                "product.template",
                "get_pos_source_location_stock",
                [this.config.id, productTmplIds]
            );
            if (!stockMap) {
                return;
            }
            if (!this.sourceStockByTmpl) {
                this.sourceStockByTmpl = {};
            }
            const productTemplates = this.models["product.template"];
            if (productTmplIds === null) {
                // Full refresh: any loaded template not in stockMap now has 0 stock
                for (const tmpl of productTemplates.getAll()) {
                    const qty = stockMap[tmpl.id] ?? stockMap[String(tmpl.id)] ?? 0;
                    this.sourceStockByTmpl[tmpl.id] = qty;
                    tmpl._pos_available_qty = qty;
                }
            } else {
                for (const [tmplIdStr, qty] of Object.entries(stockMap)) {
                    const tmplId = Number(tmplIdStr);
                    this.sourceStockByTmpl[tmplId] = qty;
                    const tmpl = productTemplates.get(tmplId);
                    if (tmpl) {
                        tmpl._pos_available_qty = qty;
                    }
                }
            }
        } catch {
            // Keep existing stock values if offline or request fails
        }
    },

    async syncAllOrders(options = {}) {
        const tmplIds = new Set();
        const candidateOrders = options.orders || [
            ...this.getPendingOrder().orderToCreate,
            ...this.getPendingOrder().orderToUpdate,
        ];
        for (const order of candidateOrders) {
            for (const line of order.lines || []) {
                const tmplId = line.product_id?.product_tmpl_id?.id;
                if (tmplId) {
                    tmplIds.add(tmplId);
                }
            }
        }

        const result = await super.syncAllOrders(options);

        if (tmplIds.size > 0) {
            await this.refreshPosSourceStock([...tmplIds]);
        }
        return result;
    },
});
