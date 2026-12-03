# Copyright 2016 Tecnativa - Sergio Teruel
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from odoo.addons.base.tests.common import BaseCommon


class TestProductVariantPrice(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(
            context=dict(cls.env.context, test_product_variant_sale_price=True)
        )
        cls.template = cls.env["product.template"]
        cls.product_product = cls.env["product.product"]
        cls.attribute = cls.env["product.attribute"]
        cls.attribute_value = cls.env["product.attribute.value"]

        cls.att_color = cls.attribute.create({"name": "color_test"})

        cls.att_color_blue = cls.attribute_value.create(
            {"name": "Blue", "attribute_id": cls.att_color.id}
        )
        cls.att_color_red = cls.attribute_value.create(
            {"name": "Red", "attribute_id": cls.att_color.id}
        )

        cls.uom_unit = cls.env.ref("uom.product_uom_unit")
        cls.uom_dozen = cls.env.ref("uom.product_uom_dozen")

        cls.product_template = cls.template.create(
            {
                "name": "Product Template",
                "list_price": 1500.00,
                "attribute_line_ids": [
                    (
                        0,
                        0,
                        {
                            "attribute_id": cls.att_color.id,
                            "value_ids": [
                                (6, 0, (cls.att_color_blue + cls.att_color_red).ids)
                            ],
                        },
                    )
                ],
                "uom_id": cls.uom_unit.id,
            }
        )

        cls.product_blue = cls.product_template.product_variant_ids.filtered(
            lambda x: x.product_template_attribute_value_ids.product_attribute_value_id
            == cls.att_color_blue
        )
        cls.product_red = cls.product_template.product_variant_ids.filtered(
            lambda x: x.product_template_attribute_value_ids.product_attribute_value_id
            == cls.att_color_red
        )

    def test_post_init_hook(self):
        from ..hooks import set_sale_price_on_variant

        self.product_template.product_variant_ids.write({"fix_price": 0.0})
        # Take account price extra
        self.product_blue.product_template_attribute_value_ids.write(
            {"price_extra": 100.00}
        )
        self.product_red.product_template_attribute_value_ids.write(
            {"price_extra": 200.00}
        )

        # Flush the records to DB before direct SQL
        self.product_template.product_variant_ids.flush_model()
        self.product_blue.product_template_attribute_value_ids.flush_model()

        set_sale_price_on_variant(self.env, self.product_template.id)
        self.product_template.product_variant_ids.invalidate_recordset()
        self.assertEqual(
            self.product_template.list_price + 100.00, self.product_blue.lst_price
        )
        self.assertEqual(
            self.product_template.list_price + 200.00, self.product_red.lst_price
        )

    def test_create_product_template(self):
        self.assertEqual(
            self.product_template.list_price,
            self.product_template.product_variant_ids[:1].lst_price,
        )

    def test_create_product_template_different_uom(self):
        new_template = self.product_template.with_context(uom=self.uom_dozen.id).copy(
            {"uom_id": self.uom_dozen.id}
        )
        self.assertEqual(
            new_template.list_price, new_template.product_variant_ids[:1].lst_price
        )

    def test_create_variant(self):
        new_variant = self.product_product.create(
            {
                "product_tmpl_id": self.product_template.id,
                "name": self.product_template.name,
            }
        )
        self.assertEqual(self.product_template.list_price, new_variant.lst_price)

    def test_create_variant_different_uom(self):
        new_variant = self.product_product.with_context(uom=self.uom_dozen.id).create(
            {
                "product_tmpl_id": self.product_template.id,
                "uom_id": self.uom_dozen.id,
                "name": self.product_template.name,
            }
        )
        self.assertEqual(self.product_template.list_price, new_variant.lst_price)

    def test_update_variant(self):
        self.product_blue.lst_price = 2000.00
        self.assertNotEqual(
            self.product_blue.lst_price, self.product_blue.product_tmpl_id.list_price
        )
        self.assertEqual(self.product_blue.lst_price, self.product_blue.fix_price)
        # to check skip_update_fix_price
        self.assertNotEqual(self.product_blue.lst_price, self.product_red.lst_price)
        self.assertEqual(self.product_red.lst_price, 1500.00)

    def test_update_variant_different_uom(self):
        self.product_blue.write({"uom_id": self.uom_dozen})
        self.product_blue.with_context(uom=self.uom_dozen.id).lst_price = 2000.00
        self.assertEqual(self.product_blue.lst_price, self.product_blue.fix_price)

    def test_update_variant_no_multiple(self):
        self.product_red.unlink()
        self.product_blue.lst_price = 2000.00
        self.assertEqual(self.product_blue.lst_price, self.product_blue.fix_price)

    def test_update_template_variant(self):
        self.product_blue.product_tmpl_id.list_price = 200
        for variant in self.product_blue.product_tmpl_id.product_variant_ids:
            self.assertEqual(self.product_blue.list_price, variant.lst_price)

    def test_add_attribute_value_keeps_variant_prices(self):
        self.product_blue.lst_price = 2000.00
        self.product_red.lst_price = 2500.00
        green = self.attribute_value.create(
            {"name": "Green", "attribute_id": self.att_color.id}
        )
        self.product_template.attribute_line_ids.write({"value_ids": [(4, green.id)]})
        self.assertEqual(self.product_blue.fix_price, 2000.00)
        self.assertEqual(self.product_red.fix_price, 2500.00)
        product_green = self.product_template.product_variant_ids - (
            self.product_blue + self.product_red
        )
        self.assertEqual(product_green.fix_price, self.product_template.list_price)

    def test_add_attribute_keeps_variant_prices(self):
        self.product_blue.lst_price = 2000.00
        self.product_red.lst_price = 2500.00
        att_size = self.attribute.create(
            {
                "name": "size_test",
                "create_variant": "no_variant",
                "value_ids": [(0, 0, {"name": "S"}), (0, 0, {"name": "M"})],
            }
        )
        self.product_template.write(
            {
                "attribute_line_ids": [
                    (
                        0,
                        0,
                        {
                            "attribute_id": att_size.id,
                            "value_ids": [(6, 0, att_size.value_ids.ids)],
                        },
                    )
                ]
            }
        )
        self.assertEqual(self.product_blue.fix_price, 2000.00)
        self.assertEqual(self.product_red.fix_price, 2500.00)

    def test_price_extra_test_disabled(self):
        from odoo.tools import config

        config["test_enable"] = False

        product = self.product_blue.with_context(test_product_variant_sale_price=False)

        # optional realistischer input
        self.product_blue.product_template_attribute_value_ids.write(
            {"price_extra": 10.0}
        )

        product.invalidate_recordset()
        product._compute_product_price_extra()

        # IMMER reset auf 0.0
        self.assertEqual(product.price_extra, 0.0)

    def test_price_extra_test_enabled_context_true(self):
        from odoo.tools import config

        config["test_enable"] = True

        product = self.product_blue.with_context(test_product_variant_sale_price=True)

        self.product_blue.product_template_attribute_value_ids.write(
            {"price_extra": 10.0}
        )

        product.invalidate_recordset()
        product._compute_product_price_extra()

        # reset passiert
        self.assertEqual(product.price_extra, 0.0)

    def test_price_extra_test_enabled_context_false(self):
        from odoo.tools import config

        config["test_enable"] = True

        product = self.product_blue.with_context(test_product_variant_sale_price=False)

        self.product_blue.product_template_attribute_value_ids.write(
            {"price_extra": 10.0}
        )

        product.invalidate_recordset()
        product._compute_product_price_extra()

        # KEIN reset → Wert bleibt erhalten
        self.assertEqual(product.price_extra, 10.0)
