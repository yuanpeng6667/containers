from lxml import etree

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class StudioCustomize(models.Model):
    _name = "x.studio.customize"
    _description = "Studio-like Customization"

    name = fields.Char(required=True, default=lambda self: _("Customization"))
    model_id = fields.Many2one("ir.model", required=True, ondelete="cascade")
    model_name = fields.Char(related="model_id.model", store=True)
    model_field_ids = fields.One2many("ir.model.fields", "model_id", string="Model Fields")

    new_field_name = fields.Char(help="Technical field name, e.g. x_priority")
    new_field_description = fields.Char(help="Field label shown in forms")
    new_field_ttype = fields.Selection(
        [
            ("char", "Text"),
            ("text", "Multiline Text"),
            ("integer", "Integer"),
            ("float", "Float"),
            ("boolean", "Checkbox"),
            ("date", "Date"),
            ("datetime", "DateTime"),
            ("selection", "Selection"),
            ("many2one", "Many2one"),
        ],
        default="char",
        required=True,
    )
    relation = fields.Char(help="For many2one: target model technical name, e.g. res.partner")
    selection_options = fields.Text(
        help="One per line: key:Label, only used when type is selection"
    )

    form_view_id = fields.Many2one(
        "ir.ui.view",
        domain="[('model', '=', model_name), ('type', '=', 'form')]",
        string="Target Form View",
    )
    anchor_field_name = fields.Char(help="Existing field after which new field should be inserted")

    created_field_id = fields.Many2one("ir.model.fields", readonly=True)
    created_view_id = fields.Many2one("ir.ui.view", readonly=True)

    def _normalize_field_name(self, raw_name):
        name = (raw_name or "").strip().lower().replace(" ", "_")
        if not name.startswith("x_"):
            name = f"x_{name}"
        return name

    def _parse_selection(self):
        self.ensure_one()
        options = []
        for line in (self.selection_options or "").splitlines():
            line = line.strip()
            if not line:
                continue
            if ":" not in line:
                raise UserError(
                    _("Selection format invalid on line '%s'. Use key:Label") % line
                )
            key, label = line.split(":", 1)
            options.append((key.strip(), label.strip()))
        if not options:
            raise UserError(_("Please provide at least one selection option"))
        return options

    def action_create_field(self):
        self.ensure_one()
        if not self.new_field_name:
            raise UserError(_("Please provide technical field name"))
        field_name = self._normalize_field_name(self.new_field_name)

        if self.env["ir.model.fields"].search_count(
            [("model", "=", self.model_name), ("name", "=", field_name)]
        ):
            raise UserError(_("Field %s already exists on model %s") % (field_name, self.model_name))

        values = {
            "name": field_name,
            "field_description": self.new_field_description or field_name,
            "model_id": self.model_id.id,
            "model": self.model_name,
            "ttype": self.new_field_ttype,
            "state": "manual",
        }

        if self.new_field_ttype == "many2one":
            if not self.relation:
                raise UserError(_("Many2one requires a target relation model"))
            values["relation"] = self.relation
        elif self.new_field_ttype == "selection":
            values["selection"] = str(self._parse_selection())

        field = self.env["ir.model.fields"].create(values)
        self.created_field_id = field
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Field created"),
                "message": _("Created %s on %s") % (field_name, self.model_name),
                "sticky": False,
                "type": "success",
            },
        }

    @api.model
    def _get_form_arch(self, view):
        if not view:
            raise UserError(_("Please select a target form view"))
        return etree.fromstring(view.arch_db.encode("utf-8"))

    def action_inject_field_in_form(self):
        self.ensure_one()
        if not self.created_field_id:
            raise UserError(_("Create field first"))
        if not self.form_view_id:
            raise UserError(_("Please select a target form view"))

        root = self._get_form_arch(self.form_view_id)
        anchor_name = self.anchor_field_name or "name"
        anchor_nodes = root.xpath(f"//field[@name='{anchor_name}']")
        if not anchor_nodes:
            raise UserError(_("Anchor field '%s' not found in selected form") % anchor_name)

        insert_xpath = f"//field[@name='{anchor_name}']"
        extension_arch = (
            "<?xml version='1.0'?>"
            "<data>"
            f"<xpath expr=\"{insert_xpath}\" position=\"after\">"
            f"<field name=\"{self.created_field_id.name}\"/>"
            "</xpath>"
            "</data>"
        )

        view = self.env["ir.ui.view"].create(
            {
                "name": f"xstudio.{self.model_name}.{self.created_field_id.name}.inherited",
                "type": "form",
                "model": self.model_name,
                "mode": "extension",
                "inherit_id": self.form_view_id.id,
                "arch": extension_arch,
            }
        )
        self.created_view_id = view

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Form updated"),
                "message": _("Inserted %s into %s")
                % (self.created_field_id.name, self.form_view_id.display_name),
                "sticky": False,
                "type": "success",
            },
        }
