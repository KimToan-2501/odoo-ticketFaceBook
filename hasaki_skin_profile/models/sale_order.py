from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    skin_profile_id = fields.Many2one(
        "hasaki.skin.profile",
        string="Hồ sơ da",
    )

    def action_confirm(self):
        # gọi logic gốc của Odoo
        res = super().action_confirm()
        # sau khi confirm, nếu có liên kết hồ sơ da thì đánh dấu Hoàn thành
        for order in self:
            if order.skin_profile_id:
                order.skin_profile_id.state = "done"
        return res
