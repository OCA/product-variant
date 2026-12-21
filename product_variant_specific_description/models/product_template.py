# Copyright 2023 ForgeFlow, S.L.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).


from odoo import api, fields, models
from odoo.fields import Domain


class ProductTemplate(models.Model):
    _inherit = "product.template"

    description = fields.Html(
        compute="_compute_description",
        search="_search_description",
        inverse="_inverse_description",
    )
    is_system_multi_lang = fields.Boolean(
        compute="_compute_is_system_multi_lang",
    )

    def _compute_is_system_multi_lang(self):
        is_multi_lang = self.env["res.lang"].search_count([]) > 1
        for rec in self:
            rec.is_system_multi_lang = is_multi_lang

    @api.model_create_multi
    def create(self, vals_list):
        templates = super().create(vals_list)
        # Variants created with the template get no description when there are
        # several of them, as the template one is only computed from a unique variant
        for template, vals in zip(templates, vals_list, strict=True):
            if vals.get("description") and len(template.product_variant_ids) > 1:
                template.product_variant_ids.description = vals["description"]
        return templates

    def _prepare_variant_values(self, combination):
        variant_dict = super()._prepare_variant_values(combination)
        variant_dict["description"] = self.description
        return variant_dict

    @api.depends_context("lang")
    @api.depends("product_variant_ids", "product_variant_ids.description")
    def _compute_description(self):
        unique_variants = self.filtered(
            lambda template: len(template.product_variant_ids) == 1
        )
        for template in unique_variants:
            template.description = template.product_variant_ids.description
        for template in self - unique_variants:
            template.description = None

    def _inverse_description(self):
        for template in self:
            if len(template.product_variant_ids) == 1:
                template.product_variant_ids.description = template.description

    def _search_description(self, operator, value):
        # Negated by the ORM, to exclude templates having any variant that matches
        if operator in Domain.NEGATIVE_OPERATORS:
            return NotImplemented
        return [("product_variant_ids.description", operator, value)]

    def open_product_variant(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "product.product",
            "view_mode": "form",
            "res_id": self.product_variant_id.id,
        }
