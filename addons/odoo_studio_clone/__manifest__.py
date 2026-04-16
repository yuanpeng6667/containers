{
    "name": "Studio Clone (Community)",
    "version": "18.0.1.0.0",
    "summary": "Low-code model and form customization similar to Odoo Studio",
    "category": "Tools",
    "license": "LGPL-3",
    "author": "Custom",
    "depends": ["base", "web"],
    "data": [
        "security/ir.model.access.csv",
        "views/studio_menus.xml",
        "views/studio_customize_views.xml",
    ],
    "application": True,
    "installable": True,
}
