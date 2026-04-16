{
    "name": "Facebook Ticket",
    "summary": "Tạo ticket khiếu nại từ Facebook Messenger",
    "version": "19.0.1.0.0",
    "author": "Toàn",
    "website": "https://pawspa.site",

    "category": "Sales/CRM",
    "depends": ["base", "mail", "sales_team"],   # nếu không dùng CRM/Sales thì chỉ cần base, mail

    'data': [
    'security/security.xml',
    'security/ir.model.access.csv',
    'views/ticket_views.xml',
],


    "application": True,          # 👈 CỰC QUAN TRỌNG: đánh dấu là 1 app
    "installable": True,
}
