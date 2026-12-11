# Copyright 2023 ForgeFlow, S.L.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo.fields import Command
from odoo.tests import tagged

from odoo.addons.base.tests.common import BaseCommon
from odoo.addons.product_variant_name.init_hook import pre_init_hook


@tagged("post_install", "-at_install")
class TestProductVariantName(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Template = cls.env["product.template"]
        cls.Product = cls.env["product.product"]
        cls.attribute = cls.env["product.attribute"].create(
            {
                "name": "Test Size",
                "value_ids": [
                    Command.create({"name": "S"}),
                    Command.create({"name": "L"}),
                ],
            }
        )

    def _attribute_line(self, attribute=None):
        attribute = attribute or self.attribute
        return Command.create(
            {
                "attribute_id": attribute.id,
                "value_ids": [Command.set(attribute.value_ids.ids)],
            }
        )

    def test_variant_name(self):
        template = self.Template.create(
            {
                "name": "Test Template",
                "attribute_line_ids": [self._attribute_line()],
            }
        )
        variants = template.product_variant_ids
        self.assertEqual(len(variants), 2)
        self.assertEqual(set(variants.mapped("name")), {"Test Template"})
        variants[0].name = "Test Variant"
        self.assertEqual(variants[0].name, "Test Variant")
        self.assertEqual(variants[1].name, "Test Template")
        self.assertEqual(template.name, "Test Template")
        copied = variants[0].copy()
        self.assertEqual(copied.name, copied.product_tmpl_id.name)

    def test_create_variant_without_template(self):
        vals_list = [
            {"name": "Test Variant 1", "type": "service"},
            {"name": "Test Variant 2", "list_price": 12.0},
        ]
        products = self.Product.create(vals_list)
        self.assertEqual(
            products.product_tmpl_id.mapped("name"),
            ["Test Variant 1", "Test Variant 2"],
        )
        self.assertEqual(products[0].product_tmpl_id.type, "service")
        self.assertEqual(products[1].product_tmpl_id.list_price, 12.0)
        for product in products:
            self.assertEqual(product.product_tmpl_id.product_variant_ids, product)
        self.assertEqual(
            vals_list[0],
            {"name": "Test Variant 1", "type": "service"},
            "The values given to create() must not be altered",
        )

    def test_create_variant_without_name(self):
        attribute = self.attribute.copy({"create_variant": "dynamic"})
        templates = self.Template.create(
            [
                {
                    "name": f"Test Dynamic {index}",
                    "attribute_line_ids": [self._attribute_line(attribute)],
                }
                for index in (1, 2)
            ]
        )
        self.assertFalse(templates.product_variant_ids)
        for template in templates:
            combination = template.attribute_line_ids.product_template_value_ids[0]
            variant = template._create_product_variant(combination)
            self.assertEqual(variant.name, template.name)
        # Several variants created at once for different templates
        products = self.Product.create(
            [{"product_tmpl_id": template.id} for template in templates]
        )
        self.assertEqual(products.mapped("name"), templates.mapped("name"))

    def test_pre_init_hook(self):
        template = self.Template.create({"name": "Test Hook"})
        self.env.cr.execute("ALTER TABLE product_product DROP COLUMN name")
        pre_init_hook(self.env)
        self.env.cr.execute(
            "SELECT name->>'en_US' FROM product_product WHERE id = %s",
            (template.product_variant_id.id,),
        )
        self.assertEqual(self.env.cr.fetchone()[0], "Test Hook")
