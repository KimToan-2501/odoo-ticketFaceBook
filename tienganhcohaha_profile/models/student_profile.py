from odoo import api, fields, models, _
from odoo.exceptions import UserError


class CoHaHaLearningGoal(models.Model):
    _name = "co_ha_ha.learning.goal"
    _description = "Mục tiêu học tập"

    name = fields.Char("Mục tiêu học tập", required=True)


class CoHaHaAvoidanceFactor(models.Model):
    _name = "co_ha_ha.avoidance.factor"
    _description = "Lưu ý/Yếu tố tránh"

    name = fields.Char("Lưu ý / Yếu tố tránh", required=True) # Ví dụ: "Không học tối", "Không học nhóm đông"


class CoHaHaCurrentRoutine(models.Model):
    _name = "co_ha_ha.current.routine"
    _description = "Routine/Thói quen hiện tại"

    name = fields.Char("Thói quen / Khó khăn hiện tại", required=True) # Ví dụ: "Tự học", "Thiếu động lực", "Sợ nói"


class CoHaHaCourseTemplate(models.Model):
    _name = "co_ha_ha.course.template"
    _description = "Gói khóa học mẫu"

    name = fields.Char("Tên gói khóa học mẫu", required=True)

    education_level = fields.Selection(
        [
            ("beginner", "Mới bắt đầu"),
            ("elementary", "Sơ cấp (A1-A2)"),
            ("intermediate", "Trung cấp (B1-B2)"),
            ("advanced", "Cao cấp (C1+)"),
        ],
        string="Trình độ phù hợp",
    )

    learning_goal_ids = fields.Many2many("co_ha_ha.learning.goal", string="Phù hợp Mục tiêu")
    avoidance_factor_ids = fields.Many2many("co_ha_ha.avoidance.factor", string="Lưu ý/Yếu tố tránh")
    recommended_products_ids = fields.Many2many(
        "product.product", string="Khóa học/Sản phẩm đề xuất"
    ) # Vẫn dùng product.product để đại diện cho Khóa học
    treatment_description = fields.Text("Mô tả nội dung gói (lộ trình học)")


class CoHaHaStudentProfile(models.Model):
    _name = "co_ha_ha.student.profile"
    _description = "Hồ sơ Học viên Tư vấn Cô Hà Hà"
    _order = "consult_date desc, id desc"

    partner_id = fields.Many2one("res.partner", string="Học viên", required=True)
    consult_date = fields.Date(string="Ngày tư vấn", default=fields.Date.context_today)
    follow_up_date = fields.Date(string="Ngày hẹn follow-up")
    
    
    consultant_id = fields.Many2one(
        "res.users", string="Nhân viên tư vấn", default=lambda self: self.env.user
    )

   
    education_level = fields.Selection(
        [
            ("beginner", "Mới bắt đầu"),
            ("elementary", "Sơ cấp (A1-A2)"),
            ("intermediate", "Trung cấp (B1-B2)"),
            ("advanced", "Cao cấp (C1+)"),
        ],
        string="Trình độ hiện tại",
    )

   
    skin_issues = fields.Char(string="Vấn đề da (text cũ)")
    allergies = fields.Char(string="Dị ứng (text cũ)")
    current_routine = fields.Text(string="Routine hiện tại (text cũ)")

    
    learning_goal_ids = fields.Many2many("co_ha_ha.learning.goal", string="Mục tiêu học tập")
    avoidance_factor_ids = fields.Many2many("co_ha_ha.avoidance.factor", string="Lưu ý/Yếu tố tránh")
    current_routine_ids = fields.Many2many(
        "co_ha_ha.current.routine", string="Thói quen / Khó khăn hiện tại"
    )
    current_routine_note = fields.Text(string="Ghi chú thêm về thói quen")

   
    course_template_id = fields.Many2one(
        "co_ha_ha.course.template", string="Gói khóa học mẫu"
    ) 

    recommended_products_ids = fields.Many2many(
        "product.product",
        "co_ha_ha_student_profile_product_rel", # Đổi tên bảng quan hệ
        "profile_id",
        "product_id",
        string="Khóa học đề xuất", # Đổi string
    )
    recommended_treatments = fields.Text(string="Lộ trình học tập đề xuất (chi tiết)") # Đổi string
    note = fields.Text(string="Ghi chú chung") # Đổi string

    sale_order_id = fields.Many2one(
        "sale.order", string="Đơn đăng ký theo tư vấn", readonly=True
    )

    state = fields.Selection(
        [
            ("new", "Mới"),
            ("in_progress", "Đang theo dõi"),
            ("done", "Đã đăng ký"), # Đổi string: Hoàn thành -> Đã đăng ký
            ("lost", "Không đăng ký"), # Đổi string: Không quay lại -> Không đăng ký
        ],
        string="Trạng thái",
        default="new",
    )

    # ===== Trạng thái =====
    def action_set_in_progress(self):
        for rec in self:
            rec.state = "in_progress"

    # Đổi tên hàm & chuỗi lỗi
    def action_set_done(self):
        for rec in self:
            rec.state = "done"

    def action_set_lost(self):
        for rec in self:
            if rec.state == "done":
                raise UserError(
                    _("Hồ sơ này đã được đánh dấu Đã đăng ký, không thể chuyển sang 'Không đăng ký'.")
                )
            rec.state = "lost"

    # ===== Áp dụng gói khóa học mẫu =====
    def action_apply_course_template(self): # Đổi tên hàm
        for rec in self:
            template = rec.course_template_id # Đổi tên field
            if not template:
                raise UserError("Vui lòng chọn một gói khóa học mẫu trước.")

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
                        "Chỉ được tạo đơn đăng ký theo tư vấn khi hồ sơ đang ở trạng thái 'Mới' hoặc 'Đang theo dõi'."
                    )
                )

            # Không cho tạo nếu đã có đơn rồi
            if profile.sale_order_id:
                raise UserError(_("Hồ sơ này đã có đơn đăng ký rồi."))

            if not profile.recommended_products_ids:
                raise UserError(_("Chưa có khóa học đề xuất để tạo đơn đăng ký."))

            order_vals = {
                "partner_id": profile.partner_id.id,
                "origin": _("Tư vấn học viên - %s") % (profile.partner_id.name or ""), # Đổi origin
                "student_profile_id": profile.id, # Đổi tên field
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