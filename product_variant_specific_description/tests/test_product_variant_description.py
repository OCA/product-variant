# Copyright 2023 ForgeFlow, S.L.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo.fields import Command
from odoo.tests import TransactionCase


class TestProductVariantDescription(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product_tmpl_model = cls.env["product.template"]
        cls.product_model = cls.env["product.product"]
        cls.uom_unit = cls.env.ref("uom.product_uom_unit")
        cls.color_attribute = cls.env["product.attribute"].create(
            {
                "name": "Base Color",
                "value_ids": [
                    Command.create({"name": "red", "sequence": 1}),
                    Command.create({"name": "white", "sequence": 2}),
                ],
            }
        )

    def test_01_product_variant_description_single_variant(self):
        # Create a product template and check that variant is created with the
        # same description
        product_tmpl = self.product_tmpl_model.create(
            {
                "name": "Test Template",
                "description": "Template description",
            }
        )
        self.assertEqual(
            product_tmpl.product_variant_id.description, product_tmpl.description
        )
        # With only one variant template and variant description must be kept aligned.
        product_tmpl.product_variant_id.write(
            {"description": "Change description in variant"}
        )
        self.assertEqual(
            product_tmpl.product_variant_id.description, product_tmpl.description
        )

    def test_02_product_variant_description_multiple_variants(self):
        attribute_lines = [
            Command.create(
                {
                    "attribute_id": self.color_attribute.id,
                    "value_ids": [Command.set(self.color_attribute.value_ids.ids)],
                }
            ),
        ]
        template, template_no_description = self.env["product.template"].create(
            [
                {
                    "name": "Sofa",
                    "uom_id": self.uom_unit.id,
                    "description": "Template description",
                    "attribute_line_ids": attribute_lines,
                },
                {"name": "Chair", "attribute_line_ids": attribute_lines},
            ]
        )
        self.assertFalse(
            any(template_no_description.product_variant_ids.mapped("description"))
        )
        self.assertEqual(len(template.product_variant_ids), 2)
        variant_1 = template.product_variant_ids[0]
        variant_2 = template.product_variant_ids[1]
        self.assertEqual(
            template.product_variant_ids.mapped("description"),
            ["<p>Template description</p>"] * 2,
        )
        variant_1.write({"description": "Description for variant 1"})
        self.assertNotEqual(template.description, variant_1.description)
        variant_2.write({"description": "Another description for variant 2"})
        self.assertNotEqual(template.description, variant_2.description)
        self.assertNotEqual(variant_1.description, variant_2.description)
        # As soon as any variant description changed, description should have
        # been cleared in the template.
        self.assertFalse(template.description)

    def test_03_search_description(self):
        attribute_lines = [
            Command.create(
                {
                    "attribute_id": self.color_attribute.id,
                    "value_ids": [Command.set(self.color_attribute.value_ids.ids)],
                }
            ),
        ]
        multi, red, green = self.product_tmpl_model.create(
            [
                {"name": "Multi", "attribute_line_ids": attribute_lines},
                {"name": "Red", "description": "red"},
                {"name": "Green", "description": "green"},
            ]
        )
        multi.product_variant_ids[0].description = "red"
        multi.product_variant_ids[1].description = "blue"
        templates = multi | red | green
        for operator, expected in (("ilike", multi | red), ("not ilike", green)):
            with self.subTest(operator=operator):
                self.assertEqual(
                    self.product_tmpl_model.search(
                        [("id", "in", templates.ids), ("description", operator, "red")]
                    ),
                    expected,
                )
