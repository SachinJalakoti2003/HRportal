from django.urls import path

from .views import (
    create_user_profile, delete_user, get_all_users, get_my_profile,
    get_user_by_id, login_user, update_user,
    
    # Employee views
    create_employee, update_employee, delete_employee, get_all_employees,
    upload_employee_document, get_employee_documents, generate_offer_letter,
    
    # HR views
    create_hr, update_hr, delete_hr, get_all_hrs,
    upload_hr_document, get_hr_documents,
    
    # Shared
    get_document_by_id, get_expiry_alerts
)

urlpatterns = [
    # ========================== USER MANAGEMENT ==========================
    path('register/', create_user_profile, name='create_profile'),
    path('login/', login_user, name='login'),
    path('users/update/<str:user_id>/', update_user),
    path('users/delete/<str:user_id>/', delete_user),
    path('users/<str:user_id>/', get_user_by_id),
    path('users/', get_all_users),
    
    # Secure Profile (User)
    path("secure/profile/", get_my_profile),

    # ======================== EMPLOYEE MANAGEMENT ========================
    path('employees/create/', create_employee),
    path('employees/update/<str:employee_id>/', update_employee),
    path('employees/delete/<str:employee_id>/', delete_employee),
    path('employees/', get_all_employees),
    
    # Employee Documents
    path('employees/<str:employee_id>/documents/upload/', upload_employee_document),
    path('employees/<str:employee_id>/documents/', get_employee_documents),
    path('employees/<str:employee_id>/generate-offer-letter/', generate_offer_letter),

    # =========================== HR MANAGEMENT ===========================
    path('hr/create/', create_hr),
    path('hr/update/<str:hr_id>/', update_hr),
    path('hr/delete/<str:hr_id>/', delete_hr),
    path('hr/', get_all_hrs),
    
    # HR Documents
    path('hr/<str:hr_id>/documents/upload/', upload_hr_document),
    path('hr/<str:hr_id>/documents/', get_hr_documents),

    # =========================== SHARED DOCUMENTS ========================
    path('documents/<str:document_id>/', get_document_by_id),

    # ============================ ANALYTICS ==============================
    path('analytics/expiry-alerts/', get_expiry_alerts),
]
