# -*- coding: utf-8 -*-
from odoo import http, _
from odoo.http import request
import logging

_logger = logging.getLogger(__name__)
#  **WEBHOOK** nhận tin từ Facebook
# Đây chính là chỗ module **làm Webhook** – nghĩa là:

# - Bạn đưa URL `/webhook/facebook` cho Facebook.
# - Facebook sẽ tự động **gọi vào URL này** khi:
#   - Cần verify (GET).
#   - Gửi message (POST).

class FacebookWebhookController(http.Controller):
    VERIFY_TOKEN = "123456"  # nhớ để trùng với Facebook

    # ================== VERIFY (GET) ==================
    @http.route(
        "/webhook/facebook",
        type="http",
        auth="public",
        methods=["GET"],
        csrf=False,
    )
    def webhook_verify(self, **kwargs):
        """Facebook gọi GET để verify webhook."""
        verify_token = kwargs.get("hub.verify_token")
        challenge = kwargs.get("hub.challenge")
        mode = kwargs.get("hub.mode")

        if verify_token == self.VERIFY_TOKEN and challenge:
            _logger.info("Facebook webhook verified with mode=%s", mode)
            return request.make_response(challenge)

        _logger.warning("Facebook webhook verify FAILED: %s", kwargs)
        return request.make_response("Invalid verification token", status=403)
    
#     - Khi bạn cấu hình webhook trong Facebook Developer:
#   - Facebook gửi **GET** đến `/webhook/facebook` kèm `hub.verify_token`, `hub.challenge`.
# - Hàm này:
#   - Kiểm tra `verify_token` có trùng với `VERIFY_TOKEN` bạn set không.
#   - Nếu đúng → trả lại `challenge` → Facebook mới chấp nhận webhook của bạn.
# - Nếu sai → trả 403.

# 👉 **Đây là phần “confirm webhook” – vẫn thuộc Webhook chứ chưa phải API call.**
# 👉 **Facebook là bên chủ động gọi đến Odoo**.  
# Đây chính là **webhook endpoint**.


    # ================== RECEIVE (POST) ==================

    @http.route(
        "/webhook/facebook",
        type="json",
        auth="public",
        methods=["POST"],
        csrf=False,
    )
    def webhook_receive(self, **kwargs):
        """Nhận message từ Facebook, tự tạo Khách hàng + Ticket."""
        payload = request.get_json_data() or {}
        _logger.info("FB Webhook payload: %s", payload)

        if payload.get("object") != "page":
            return {"status": "ignored"}

        Ticket = request.env["fb.ticket"].sudo()
        Msg = request.env["fb.ticket.message"].sudo()
        Partner = request.env["res.partner"].sudo()

        param_env = request.env["ir.config_parameter"].sudo()
        page_token = param_env.get_param("fb_ticket.page_access_token")

        for entry in payload.get("entry", []):
            for msg_event in entry.get("messaging", []):
                if "message" not in msg_event:
                    continue

                sender = msg_event.get("sender", {}).get("id")
                message = msg_event.get("message", {})
                text = message.get("text")

                if not (sender and text):
                    continue

                _logger.info("FB message from %s: %s", sender, text)

                # 1) Tìm hoặc tạo res.partner: dùng ref = PSID
                partner = Partner.search([("ref", "=", sender)], limit=1)

                if not partner:
                    vals = {"ref": sender}
                    fb_name = None

                    # Nếu có Page Token thì thử gọi Graph API lấy tên
                    if page_token:
                        try:
                            resp = requests.get(
                                f"https://graph.facebook.com/v19.0/{sender}",
                                params={
                                    "fields": "name",
                                    "access_token": page_token,
                                },
                                timeout=5,
                            )
                            if resp.ok:
                                info = resp.json()
                                fb_name = info.get("name")
                            else:
                                _logger.warning(
                                    "Get FB name failed for %s: %s - %s",
                                    sender,
                                    resp.status_code,
                                    resp.text,
                                )
                        except Exception:
                            _logger.exception(
                                "Error calling Graph API for PSID %s", sender
                            )

                    # Nếu lấy được tên thì dùng, không thì fallback
                    if fb_name:
                        vals["name"] = fb_name
                    else:
                        vals["name"] = "Facebook User %s" % sender

                    partner = Partner.create(vals)
                    _logger.info(
                        "Created new partner id=%s for PSID=%s (name=%s)",
                        partner.id,
                        sender,
                        partner.name,
                    )


                # 2) Tìm ticket đang mở cho PSID này
                ticket = Ticket.search(
                    [
                        ("facebook_psid", "=", sender),
                        ("state", "!=", "done"),
                    ],
                    limit=1,
                )

                # 3) Tạo hoặc cập nhật ticket, luôn gắn partner_id
                if not ticket:
                    ticket = Ticket.create(
                        {
                            "name": text[:100],
                            "facebook_psid": sender,
                            "message_text": text,
                            "partner_id": partner.id,
                        }
                    )
                    ticket.assign_default_sale()
                    _logger.info(
                        "Created new fb.ticket id=%s for PSID=%s",
                        ticket.id,
                        sender,
                    )
                else:
                    ticket.message_text = text
                    ticket.partner_id = partner.id  # luôn đảm bảo đã gắn khách hàng

                # 4) Log vào chatter
                ticket.message_post(
                    body=_("Tin nhắn mới từ Facebook:<br/><pre>%s</pre>") % text
                )

                # 5) Lưu lịch sử tin nhắn (IN)
                Msg.create(
                    {
                        "ticket_id": ticket.id,
                        "direction": "in",
                        "author": "customer",
                        "body": text,
                    }
                )

        return {"status": "ok"}
