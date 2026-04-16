# -*- coding: utf-8 -*-
# `models/ticket.py` – model chính `fb.ticket` + gọi API Facebook
from odoo import api, fields, models, _
from odoo.exceptions import UserError
import requests


class FbTicket(models.Model):
    _name = "fb.ticket"
    _description = "Facebook Ticket"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc"

    name = fields.Char("Tiêu đề", required=True, tracking=True)
    facebook_psid = fields.Char("Facebook PSID", required=True, index=True)
    partner_id = fields.Many2one("res.partner", string="Khách hàng", tracking=True)
    user_id = fields.Many2one("res.users", string="Sales phụ trách", tracking=True)

    state = fields.Selection(
        [
            ("new", "Mới"),
            ("in_progress", "Đang xử lý"),
            ("done", "Hoàn tất"),
        ],
        string="Trạng thái",
        default="new",
        tracking=True,
    )

    # Nội dung mới nhất nhận từ Facebook
    message_text = fields.Text("Nội dung từ Facebook", tracking=True)

    # Nội dung sẽ gửi trả lời
    reply_message = fields.Text("Nội dung trả lời", tracking=True)

    # Lịch sử chat dạng hộp thoại (tách khỏi mail.thread.message_ids)
    conversation_ids = fields.One2many(
        "fb.ticket.message",
        "ticket_id",
        string="Trao đổi",
    )

    # ================= GÁN SALES MẶC ĐỊNH =================
    def assign_default_sale(self):
        """Gán mặc định 1 user xử lý ticket (ưu tiên admin)."""
        for ticket in self:
            if ticket.user_id:
                continue

            # cố gắng lấy admin
            user = self.env.ref("base.user_admin", raise_if_not_found=False)
            if not user:
                user = self.env.user

            if user:
                ticket.user_id = user.id

    # =============== GỬI TRẢ LỜI VỀ FACEBOOK ===============
    #### Hàm **`action_send_fb_reply`** – **GỌI API FACEBOOK (outbound API)**
    def action_send_fb_reply(self):
        Msg = self.env["fb.ticket.message"].sudo()

        for ticket in self:
            if not ticket.facebook_psid:
                raise UserError(_("Không có Facebook PSID, không thể gửi trả lời."))

            if not ticket.reply_message:
                raise UserError(_("Hãy nhập 'Nội dung trả lời' trước khi gửi."))

            # lấy PAGE ACCESS TOKEN từ System Parameters
            ir_config = self.env["ir.config_parameter"].sudo()
            page_token = ir_config.get_param("fb_ticket.page_access_token")

            if not page_token:
                raise UserError(
                    _(
                        "Chưa cấu hình PAGE ACCESS TOKEN.\n"
                        "Vào Settings → Technical → System Parameters,\n"
                        "tạo key: fb_ticket.page_access_token với value là Page Access Token."
                    )
                )

            url = (
                "https://graph.facebook.com/v19.0/me/messages"
                f"?access_token={page_token}"
            )

            payload = {
                "recipient": {"id": ticket.facebook_psid},
                "messaging_type": "RESPONSE",
                "message": {"text": ticket.reply_message},
            }

            headers = {"Content-Type": "application/json"}

            try:
                # `requests.post` gửi request tới **Graph API** `/me/messages`.
                resp = requests.post(url, json=payload, headers=headers, timeout=10)
            except Exception as e:
                raise UserError(_("Không gọi được Facebook API: %s") % e)

            if not resp.ok:
                raise UserError(_("Facebook trả về lỗi:\n%s") % resp.text)

            # log vào chatter
            ticket.message_post(
                body=_("Đã gửi trả lời tới Facebook:<br/><pre>%s</pre>")
                % ticket.reply_message
            )

            # lưu vào bảng fb.ticket.message (hướng OUT)
            Msg.create(
                {
                    "ticket_id": ticket.id,
                    "direction": "out",
                    "author": "agent",
                    "body": ticket.reply_message,
                }
            )

# - **Đây chính là phần _API Client_ gọi ra Facebook: (Odoo gọi ra Facebook) **
#   - Lấy `PAGE ACCESS TOKEN` từ System Parameters (`fb_ticket.page_access_token`).
#   - Dùng thư viện `requests.post` gửi request tới **Graph API** `/me/messages`.
#   - Truyền:
#     - `recipient.id` = `facebook_psid` của khách.
#     - `message.text` = nội dung `reply_message` mà agent nhập trong Odoo.
# - Nếu Facebook trả lỗi → ném `UserError`.
# - Sau khi gửi thành công:
#   - Ghi log vào chatter (`message_post`).
#   - Tạo 1 record `fb.ticket.message` với `direction="out"` để lưu lịch sử trả lời.

# 👉 **Kết luận:** `action_send_fb_reply` **là nơi module đóng vai trò "client gọi API Facebook"**.


    # ================= QUY TRÌNH XỬ LÝ =================
    def action_start_processing(self):
        """Nhấn khi bắt đầu xử lý ticket."""
        for ticket in self:
            if ticket.state == "done":
                raise UserError(_("Ticket đã hoàn tất, không thể mở lại."))
            if ticket.state != "in_progress":
                ticket.state = "in_progress"
                ticket.message_post(
                    body=_("Đã chuyển sang trạng thái *Đang xử lý*.")
                )

    def action_mark_done(self):
        """Nhấn khi xử lý xong ticket."""
        for ticket in self:
            if ticket.state == "new":
                raise UserError(
                    _("Hãy chuyển sang 'Đang xử lý' rồi mới chuyển 'Hoàn tất'.")
                )
            if ticket.state != "done":
                ticket.state = "done"
                ticket.message_post(
                    body=_("Đã chuyển sang trạng thái *Hoàn tất*.")
                )

# ================= MỞ RỘNG RES.PARTNER =================
# ==============================
# EXTEND RES.PARTNER (SAFE ZONE)
# ==============================

from odoo import models, fields

class ResPartner(models.Model):
    _inherit = "res.partner"

    facebook_psid = fields.Char("Facebook PSID", index=True)





# - Đây là model `fb.ticket`:
#   - Mỗi record = 1 **ticket khiếu nại / hội thoại** từ 1 khách Facebook.
#   - `facebook_psid`: ID người dùng Facebook.
#   - `partner_id`: link tới khách hàng trong Odoo.
#   - `user_id`: người phụ trách ticket.
#   - `state`: trạng thái `new`, `in_progress`, `done`.
#   - `message_text`: nội dung mới nhất từ Facebook.
#   - `reply_message`: nội dung mà nhân viên chuẩn bị gửi trả lời.
#   - `conversation_ids`: list lịch sử chat (link tới `fb.ticket.message`).
