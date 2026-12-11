This module allows having different product variant names than the name
of their template.

Variants created without a template (e.g. a ``product.product`` data
record) get a template named like them. Variants created for a template
without a name (e.g. the dynamic variants created by the product
configurator) take the name of their template.

Since Odoo 20.0 the variant form is built on the template form, where the
name is editable, so the module no longer needs to extend the former
"easy edit" variant form.
