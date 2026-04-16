from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    # Đổi tên field và model
    student_profile_id = fields.Many2one(
        "co_ha_ha.student.profile",
        string="Hồ sơ Học viên",
    )

    def action_confirm(self):
        # gọi logic gốc của Odoo
        res = super().action_confirm()
        # sau khi confirm, nếu có liên kết hồ sơ học viên thì đánh dấu Đã đăng ký
        for order in self:
            if order.student_profile_id:
                order.student_profile_id.state = "done" # 'done' tương ứng với 'Đã đăng ký'
        return res