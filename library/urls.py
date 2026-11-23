from django.urls import path
from . import views

urlpatterns = [
    path('', views.book_list, name='book_list'),
    path('books/<int:book_id>/request/', views.request_loan, name='request_loan'),
    path('books/add/', views.add_book, name='add_book'),
    path('loans/', views.loan_list, name='loan_list'),
    path('loans/<int:loan_id>/approve/', views.approve_loan, name='approve_loan'),
    path('loans/<int:loan_id>/reject/', views.reject_loan, name='reject_loan'),
]