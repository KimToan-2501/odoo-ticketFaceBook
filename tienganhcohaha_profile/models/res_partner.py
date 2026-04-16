from odoo import fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    # Đổi tên field và model
    student_profile_ids = fields.One2many(
        "co_ha_ha.student.profile",
        "partner_id",
        string="Hồ sơ Học viên",
    )

    student_profile_count = fields.Integer(
        string="Số hồ sơ học viên",
        compute="_compute_student_profile_count", # Đổi tên hàm
    )

    def _compute_student_profile_count(self):
        for partner in self:
            partner.student_profile_count = len(partner.student_profile_ids)

    def action_view_student_profiles(self): # Đổi tên hàm
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Hồ sơ Học viên Tư vấn", # Đổi name
            "res_model": "co_ha_ha.student.profile", # Đổi res_model
            "view_mode": "list,form",
            "domain": [("partner_id", "=", self.id)],
            "context": {"default_partner_id": self.id},
        }