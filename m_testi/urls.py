from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('student/<int:student_id>/exam/<int:exam_id>/', views.student_test_view, name='student_test'),
    path('stats/<int:student_id>/<int:exam_id>/', views.student_stats_api, name='student_stats'),
    
    # 📌 YANGI: finish_view uchun URL qo'shing
    path('finish/<int:student_id>/', views.finish_view, name='finish_view'),
]