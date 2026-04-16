from odoo import models, fields

class FbTicketMessage(models.Model):
    _name = "fb.ticket.message"
    _description = "Facebook Ticket Message"
    _order = "create_date asc"

    ticket_id = fields.Many2one(
        "fb.ticket",
        string="Ticket",
        required=True,
        ondelete="cascade",
    )
    direction = fields.Selection(
        [
            ("in", "Từ khách"),
            ("out", "Từ nhân viên"),
        ],
        string="Chiều",
        required=True,
        default="in",
    )
    author = fields.Char("Người gửi")
    body = fields.Text("Nội dung")

# **Ý nghĩa:**

# - Đây là model **`fb.ticket.message`**, dùng để lưu lại từng dòng chat trong 1 ticket:
#   - `ticket_id`: liên kết về ticket chính (`fb.ticket`).
#   - `direction`: chiều tin nhắn – **in** = khách gửi vào; **out** = nhân viên trả lời.
#   - `author`: ghi ai gửi (vd: “customer” hoặc “agent”).
#   - `body`: nội dung chat.
# - Đây **không phải API, không phải webhook**, mà chỉ là _model dữ liệu_ trong Odoo.

# ---