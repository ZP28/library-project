from django.urls import path

from . import views

urlpatterns = [
    path('', views.book_list, name='book_list'),

    path('books/add/', views.add_book, name='add_book'),
    path('books/<int:book_id>/', views.book_detail, name='book_detail'),
    path('books/<int:book_id>/edit/', views.edit_book, name='edit_book'),
    path('books/<int:book_id>/delete/', views.delete_book, name='delete_book'),
    path('books/<int:book_id>/request/', views.request_loan, name='request_loan'),

    path('loans/', views.loan_list, name='loan_list'),
    path('loans/request/', views.loan_request, name='loan_request'),
    path('loans/<int:loan_id>/approve/', views.approve_loan, name='approve_loan'),
    path('loans/<int:loan_id>/reject/', views.reject_loan, name='reject_loan'),
    path('loans/<int:loan_id>/return/', views.return_loan, name='return_loan'),
    path('loans/<int:loan_id>/renew/', views.request_renewal, name='request_renewal'),
    path('loans/<int:loan_id>/renew/approve/', views.approve_renewal, name='approve_renewal'),
    path('loans/<int:loan_id>/renew/reject/', views.reject_renewal, name='reject_renewal'),

    path('my-loans/', views.my_loans, name='my_loans'),
    path('dashboard/', views.dashboard, name='dashboard'),
]
