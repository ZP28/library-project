from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from .forms import BookForm, BookSearchForm
from .models import Book, Loan

SEP = '_' + '_'
LOAN_DAYS = 14
FINE_PER_DAY = 5000


def is_librarian(user):
    return user.is_authenticated and user.role == 'librarian'


librarian_required = user_passes_test(is_librarian, login_url='login')
def book_list(request):
    books = Book.objects.all().order_by('title')
    form = BookSearchForm(request.GET)

    if form.is_valid():
        q = form.cleaned_data['q']
        if q:
            books = books.filter(
                Q(**{'title' + SEP + 'icontains': q})
                | Q(**{'author' + SEP + 'icontains': q})
                | Q(**{'subject' + SEP + 'icontains': q})
            )
        if form.cleaned_data['only_available']:
            books = books.filter(**{'available_copies' + SEP + 'gt': 0})

    paginator = Paginator(books, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    page_obj.object_list = list(page_obj.object_list)
    my_loans = {}
    if request.user.is_authenticated:
        loans = (
            Loan.objects.filter(member=request.user)
            .exclude(status=Loan.Status.REJECTED)
            .exclude(status=Loan.Status.RETURNED)
        )
        for loan in loans:
            my_loans[loan.book_id] = loan
    for book in page_obj.object_list:
        book.my_loan = my_loans.get(book.id)

    params = request.GET.copy()
    params.pop('page', None)

    return render(request, 'library/book_list.html', {
        'page_obj': page_obj,
        'form': form,
        'params': params.urlencode(),
    })
@login_required
@require_POST
def request_loan(request, book_id):
    book = get_object_or_404(Book, id=book_id)

    if request.user.role != 'member':
        messages.error(request, 'فقط اعضای کتابخانه می‌توانند امانت بگیرند.')
        return redirect('book_list')

    if not book.is_available:
        messages.error(request, 'این کتاب فعلاً موجود نیست.')
        return redirect('book_list')

    already = (
        Loan.objects.filter(member=request.user, book=book)
        .exclude(status=Loan.Status.REJECTED)
        .exclude(status=Loan.Status.RETURNED)
        .exists()
    )
    if already:
        messages.error(request, 'شما قبلاً برای این کتاب درخواست داده‌اید.')
        return redirect('book_list')

    Loan.objects.create(member=request.user, book=book)
    messages.success(request, 'درخواست امانت ثبت شد و منتظر تایید کتابدار است.')
    return redirect('book_list')
@librarian_required
def add_book(request):
    if request.method == 'POST':
        form = BookForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'کتاب با موفقیت ثبت شد.')
            return redirect('book_list')
    else:
        form = BookForm()
    return render(request, 'library/book_form.html', {'form': form})


@librarian_required
def loan_list(request):
    loans = Loan.objects.select_related('member', 'book').order_by('-requested_at')
    return render(request, 'library/loan_list.html', {'loans': loans})
@librarian_required
@require_POST
def approve_loan(request, loan_id):
    loan = get_object_or_404(Loan, id=loan_id)

    if loan.status != Loan.Status.PENDING:
        messages.error(request, 'این درخواست قبلاً بررسی شده است.')
        return redirect('loan_list')

    if not loan.book.is_available:
        messages.error(request, 'موجودی این کتاب تمام شده است.')
        return redirect('loan_list')

    loan.status = Loan.Status.ACTIVE
    loan.due_date = timezone.localdate() + timedelta(days=LOAN_DAYS)
    loan.save()

    book = loan.book
    book.available_copies -= 1
    book.save()

    messages.success(request, 'درخواست تایید شد.')
    return redirect('loan_list')


@librarian_required
@require_POST
def reject_loan(request, loan_id):
    loan = get_object_or_404(Loan, id=loan_id)

    if loan.status != Loan.Status.PENDING:
        messages.error(request, 'این درخواست قبلاً بررسی شده است.')
        return redirect('loan_list')

    loan.status = Loan.Status.REJECTED
    loan.save()

    messages.success(request, 'درخواست رد شد.')
    return redirect('loan_list')


@librarian_required
@require_POST
def return_loan(request, loan_id):
    loan = get_object_or_404(Loan, id=loan_id)

    if loan.status != Loan.Status.ACTIVE:
        messages.error(request, 'این امانت فعال نیست.')
        return redirect('loan_list')

    today = timezone.localdate()
    late_days = 0
    if loan.due_date and today > loan.due_date:
        late_days = (today - loan.due_date).days

    loan.return_date = today
    loan.status = Loan.Status.RETURNED
    loan.fine_amount = late_days * FINE_PER_DAY
    loan.save()

    book = loan.book
    book.available_copies += 1
    book.save()

    messages.success(request, 'بازگشت ثبت شد. جریمه: %d تومان' % loan.fine_amount)
    return redirect('loan_list')