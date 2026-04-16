{
    "name": "Hồ sơ Học viên",
    "summary": "Hồ sơ học viên & tư vấn tiếng Anh, gắn với khách hàng và đơn hàng",
    "version": "1.0",
    "category": "Sales",
    "author": "Cao Phan Hoang Phuong",
    "license": "LGPL-3",
    "depends": [
        "base",
        "sale",
        "contacts",
        "product",
        "hr", # Thêm hr để lấy hr.employee cho trường consultant_id
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/student_profile_views.xml", 
        "views/res_partner_views.xml",
        "views/menu_views.xml",
    ],
    "application": False,
    "installable": True,
}