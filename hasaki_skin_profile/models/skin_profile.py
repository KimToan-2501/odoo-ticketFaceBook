# Tập tin models/skin_profile.py
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class HasakiSkinIssue(models.Model):
    _name = "hasaki.skin.issue"
    _description = "Vấn đề da"

    name = fields.Char("Tên vấn đề da", required=True)


class HasakiSkinAllergy(models.Model):
    _name = "hasaki.skin.allergy"
    _description = "Dị ứng / Thành phần tránh"

    name = fields.Char("Dị ứng / Thành phần", required=True)


class HasakiSkinRoutineItem(models.Model):
    _name = "hasaki.skin.routine.item"
    _description = "Bước trong routine hiện tại"

    name = fields.Char("Bước routine / Sản phẩm", required=True)


class HasakiSkinTreatmentTemplate(models.Model):
    _name = "hasaki.skin.treatment.template"
    _description = "Lộ trình điều trị mẫu"

    name = fields.Char("Tên lộ trình", required=True)

    skin_type = fields.Selection(
        [
            ("dry", "Da khô"),
            ("oily", "Da dầu"),
            ("combo", "Da hỗn hợp"),
            ("sensitive", "Da nhạy cảm"),
            ("normal", "Da thường"),
        ],
        string="Loại da phù hợp",
    )

    skin_issue_ids = fields.Many2many("hasaki.skin.issue", string="Phù hợp vấn đề da")
    allergy_ids = fields.Many2many("hasaki.skin.allergy", string="Lưu ý dị ứng")
    recommended_products_ids = fields.Many2many(
        "product.product", string="Sản phẩm khuyến nghị"
    )
    treatment_description = fields.Text("Mô tả liệu trình (spa + routine)")


class HasakiSkinProfile(models.Model):
    _name = "hasaki.skin.profile"
    _description = "Hồ sơ da khách hàng Hasaki"
    _order = "consult_date desc, id desc"

    partner_id = fields.Many2one("res.partner", string="Khách hàng", required=True)
    consult_date = fields.Date(string="Ngày tư vấn", default=fields.Date.context_today)
    follow_up_date = fields.Date(string="Ngày hẹn follow-up")
    consultant_id = fields.Many2one(
        "res.users", string="Nhân viên tư vấn", default=lambda self: self.env.user
    )

    skin_type = fields.Selection(
        [
            ("dry", "Da khô"),
            ("oily", "Da dầu"),
            ("combination", "Da hỗn hợp"),
            ("sensitive", "Da nhạy cảm"),
            ("normal", "Da thường"),
        ],
        string="Loại da",
    )

    # thêm 3 field “legacy”


# ====== CÁC FIELD TEXT CŨ (để tránh lỗi các view cũ) ======
    skin_issues = fields.Char(
        string="Vấn đề da (text cũ)",
        help="Field cũ, giữ lại để tránh lỗi view cũ. Không dùng trong giao diện mới."
    )
    allergies = fields.Char(
        string="Dị ứng (text cũ)",
        help="Field cũ, giữ lại để tránh lỗi view cũ. Không dùng trong giao diện mới."
    )
    current_routine = fields.Text(
        string="Routine hiện tại (text cũ)",
        help="Field cũ, giữ lại để tránh lỗi view cũ. Không dùng trong giao diện mới."
    )


    # mới: dùng Many2many để gợi ý + tạo mới
    skin_issue_ids = fields.Many2many("hasaki.skin.issue", string="Vấn đề da")
    allergy_ids = fields.Many2many("hasaki.skin.allergy", string="Dị ứng / Thành phần tránh")
    routine_item_ids = fields.Many2many(
        "hasaki.skin.routine.item", string="Routine hiện tại"
    )
    current_routine_note = fields.Text(string="Ghi chú routine")

    treatment_template_id = fields.Many2one(
        "hasaki.skin.treatment.template", string="Lộ trình gợi ý"
    )

    recommended_products_ids = fields.Many2many(
        "product.product",
        "hasaki_skin_profile_product_rel",
        "profile_id",
        "product_id",
        string="Sản phẩm khuyến nghị",
    )
    recommended_treatments = fields.Text(string="Liệu trình đề xuất")
    note = fields.Text(string="Ghi chú thêm")

    sale_order_id = fields.Many2one(
        "sale.order", string="Đơn hàng theo tư vấn", readonly=True
    )

    state = fields.Selection(
        [
            ("new", "Mới"),
            ("in_progress", "Đang theo dõi"),
            ("done", "Hoàn thành"),
            ("lost", "Không quay lại"),
        ],
        string="Trạng thái",
        default="new",
    )

    # ===== Trạng thái =====
    def action_set_in_progress(self):
        for rec in self:
            rec.state = "in_progress"

    def action_set_done(self):
        for rec in self:
            rec.state = "done"

    def action_set_lost(self):
        for rec in self:
            if rec.state == "done":
                raise UserError(
                    _("Hồ sơ này đã được đánh dấu Hoàn thành, không thể chuyển sang 'Không quay lại'.")
                )
            rec.state = "lost"

    # ===== Áp dụng lộ trình mẫu =====
    def action_apply_treatment_template(self):
        for rec in self:
            template = rec.treatment_template_id
            if not template:
                raise UserError("Vui lòng chọn một lộ trình gợi ý trước.")

            # Gán sản phẩm
            rec.recommended_products_ids = [(6, 0, template.recommended_products_ids.ids)]

            # Gán mô tả liệu trình
            rec.recommended_treatments = template.treatment_description


        # ===== Tạo đơn hàng theo tư vấn =====
    def action_create_sale_order(self):
        for profile in self:
            # CHỈ cho tạo đơn khi hồ sơ đang ở 'new' hoặc 'in_progress'
            if profile.state not in ("new", "in_progress"):
                raise UserError(
                    _(
                        "Chỉ được tạo đơn hàng theo tư vấn khi hồ sơ đang ở trạng thái 'Mới' hoặc 'Đang theo dõi'."
                    )
                )

            # Không cho tạo nếu đã có đơn rồi
            if profile.sale_order_id:
                raise UserError(_("Hồ sơ này đã có đơn hàng theo tư vấn rồi."))

            if not profile.recommended_products_ids:
                raise UserError(_("Chưa có sản phẩm khuyến nghị để tạo đơn hàng."))

            order_vals = {
                "partner_id": profile.partner_id.id,
                "origin": _("Tư vấn da - %s") % (profile.partner_id.name or ""),
                "skin_profile_id": profile.id,
                "order_line": [],
            }
            for product in profile.recommended_products_ids:
                order_vals["order_line"].append(
                    (0, 0, {"product_id": product.id, "product_uom_qty": 1.0})
                )

            order = self.env["sale.order"].create(order_vals)
            profile.sale_order_id = order.id

            # Sau khi tạo đơn thì set về 'Đang theo dõi'
            profile.state = "in_progress"

            return {
                "type": "ir.actions.act_window",
                "res_model": "sale.order",
                "view_mode": "form",
                "res_id": order.id,
            }
