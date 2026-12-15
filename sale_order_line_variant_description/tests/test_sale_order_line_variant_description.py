# Copyright 2015-17 Alex Comba - Agile Business Group
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import Command

from odoo.addons.base.tests.common import BaseCommon


class TestSaleOrderLineVariantDescription(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.attribute = cls.env["product.attribute"].create(
            {
                "name": "Test size",
                "value_ids": [
                    Command.create({"name": "S"}),
                    Command.create({"name": "L"}),
                ],
            }
        )
        cls.template = cls.env["product.template"].create(
            {
                "name": "Test shirt",
                "description_sale": "Template description",
                "attribute_line_ids": [
                    Command.create(
                        {
                            "attribute_id": cls.attribute.id,
                            "value_ids": [Command.set(cls.attribute.value_ids.ids)],
                        }
                    )
                ],
            }
        )
        cls.variant_s, cls.variant_l = cls.template.product_variant_ids
        cls.variant_s.variant_description_sale = "Small variant description"

    def _create_lines(self, products):
        order = self.env["sale.order"].create({"partner_id": self.partner.id})
        return self.env["sale.order.line"].create(
            [{"order_id": order.id, "product_id": p.id} for p in products]
        )

    def test_line_name_uses_variant_description(self):
        line_s, line_l = self._create_lines(self.variant_s + self.variant_l)
        with self.subTest("variant with description"):
            self.assertEqual(line_s.name, "Small variant description")
        with self.subTest("variant without description falls back to core"):
            self.assertEqual(line_l.name, "Template description")
        with self.subTest("changing the product recomputes the name"):
            line_s.product_id = self.variant_l
            self.assertEqual(line_s.name, "Template description")
            line_s.product_id = self.variant_s
            self.assertEqual(line_s.name, "Small variant description")

    def test_line_without_product(self):
        order = self.env["sale.order"].create({"partner_id": self.partner.id})
        line = self.env["sale.order.line"].create(
            {"order_id": order.id, "display_type": "line_note", "name": "Note"}
        )
        self.assertEqual(line.name, "Note")

    def test_sales_user_and_variant_form_view(self):
        user = self.env["res.users"].create(
            {
                "name": "Test salesman",
                "login": "test_salesman_variant_desc",
                "group_ids": [
                    Command.set([self.env.ref("sales_team.group_sale_salesman").id])
                ],
            }
        )
        line = self._create_lines(self.variant_s).with_user(user)
        self.assertEqual(line.name, "Small variant description")
        arch = self.env["product.product"].get_view(
            self.env.ref("product.product_normal_form_view").id
        )["arch"]
        self.assertIn("variant_description_sale", arch)
