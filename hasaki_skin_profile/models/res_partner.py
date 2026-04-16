# -*- coding: utf-8 -*-res_partner.py

from odoo import models, fields, api


class ResPartner(models.Model):
    _inherit = "res.partner"

    # =========================
    # 1. Quan hệ với hồ sơ da
    # =========================
    # Một khách hàng có N hồ sơ da (mỗi lần tư vấn là 1 bản ghi)
    skin_profile_ids = fields.One2many(
        "hasaki.skin.profile",
        "partner_id",
        string="Hồ sơ da",
    )

    # Đếm số hồ sơ da để hiện trên smart button
    skin_profile_count = fields.Integer(
        string="Số hồ sơ da",
        compute="_compute_skin_profile_count",
        readonly=True,
    )

    # =========================
    # 2. Compute số hồ sơ da
    # =========================
    @api.depends("skin_profile_ids")
    def _compute_skin_profile_count(self):
        """Đếm nhanh số hồ sơ da cho từng khách hàng."""
        # dùng read_group cho nhanh nếu có nhiều dữ liệu
        SkinProfile = self.env["hasaki.skin.profile"]
        data = SkinProfile.read_group(
            [("partner_id", "in", self.ids)],
            ["partner_id"],
            ["partner_id"],
        )
        counts = {item["partner_id"][0]: item["partner_id_count"] for item in data}
        for partner in self:
            partner.skin_profile_count = counts.get(partner.id, 0)

    # =========================
    # 3. Action mở danh sách hồ sơ da
    # =========================
    def action_open_skin_profiles(self):
        """
        Mở màn hình danh sách hồ sơ da, lọc theo khách hàng hiện tại.

        Hàm này được gọi từ smart button "Hồ sơ da" trên form Liên hệ.
        """
        self.ensure_one()

        # Lấy action list hồ sơ da (đã khai báo trong XML menu / action)
        action = self.env.ref(
            "hasaki_skin_profile.action_hasaki_skin_profile"
        ).read()[0]

        # Chỉ hiển thị hồ sơ của đúng khách này
        action["domain"] = [("partner_id", "=", self.id)]

        # Ghi đè context (KHÔNG dùng update để tránh lỗi context dạng string)
        action["context"] = {
            # khi tạo mới hồ sơ da từ đây, tự fill sẵn khách hàng
            "default_partner_id": self.id,
            # nếu có search view, tự filter theo khách này
            "search_default_partner_id": self.id,
        }

        return action
