from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import User

from .forms import BookForm, BookSearchForm, LoanRequestForm, ReturnBookForm
from .models import Book, Loan


LOAN_DAYS = 14
FINE_PER_DAY = 5000


def is_librarian(user):
    return user.is_authenticated and user.role == User.Role.LIBRARIAN


librarian_required = user_passes_test(
    is_librarian,
    login_url='login'
)


def _has_open_loan(member, book):
    return (
        Loan.objects.filter(member=member, book=book)
        .exclude(status=Loan.Status.REJECTED)
        .exclude(status=Loan.Status.RETURNED)
        .exists()
    )


def _create_loan(request, book):
    """ثبت درخواست امانت پس از بررسی شرایط. در صورت موفقیت True برمی‌گرداند."""
    if request.user.role != User.Role.MEMBER:
        messages.error(request, 'فقط اعضای کتابخانه می‌توانند امانت بگیرند.')
        return False

    if not book.is_available:
        messages.error(request, 'این کتاب فعلاً موجود نیست.')
        return False

    if _has_open_loan(request.user, book):
        messages.error(request, 'شما قبلاً برای این کتاب درخواست داده‌اید.')
        return False

    Loan.objects.create(member=request.user, book=book)
    messages.success(request, 'درخواست امانت ثبت شد و منتظر تأیید کتابدار است.')
    return True


# صفحه اصلی و فهرست کتاب‌ها
def book_list(request):
    books = Book.objects.all().order_by('title')
    form = BookSearchForm(request.GET)

    if form.is_valid():
        q = form.cleaned_data['q']

        if q:
            books = books.filter(
                Q(title__icontains=q)
                | Q(author__icontains=q)
                | Q(subject__icontains=q)
            )

        if form.cleaned_data['only_available']:
            books = books.filter(available_copies__gt=0)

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


# نمایش جزئیات یک کتاب
def book_detail(request, book_id):
    book = get_object_or_404(Book, id=book_id)

    my_loan = None
    if request.user.is_authenticated:
        my_loan = (
            Loan.objects.filter(member=request.user, book=book)
            .exclude(status=Loan.Status.REJECTED)
            .exclude(status=Loan.Status.RETURNED)
            .first()
        )

    loans = None
    if is_librarian(request.user):
        loans = (
            book.loans.select_related('member')
            .order_by('-requested_at')[:10]
        )

    return render(request, 'library/book_detail.html', {
        'book': book,
        'my_loan': my_loan,
        'loans': loans,
        'active_loans_count': book.loans.filter(
            status=Loan.Status.ACTIVE
        ).count(),
    })


# ثبت درخواست امانت (نمایش صفحه تأیید در GET و ثبت در POST)
@login_required
def request_loan(request, book_id):
    book = get_object_or_404(Book, id=book_id)

    if request.user.role != User.Role.MEMBER:
        messages.error(request, 'فقط اعضای کتابخانه می‌توانند امانت بگیرند.')
        return redirect('book_detail', book_id=book.id)

    if request.method == 'GET':
        if not book.is_available:
            messages.error(request, 'این کتاب فعلاً موجود نیست.')
            return redirect('book_detail', book_id=book.id)

        if _has_open_loan(request.user, book):
            messages.error(request, 'شما قبلاً برای این کتاب درخواست داده‌اید.')
            return redirect('my_loans')

        return render(request, 'library/loan_form.html', {
            'book': book,
            'mode': 'confirm',
        })

    if _create_loan(request, book):
        return redirect('my_loans')

    return redirect('book_detail', book_id=book.id)


# فرم عمومی درخواست امانت
@login_required
def loan_request(request):
    if request.user.role != User.Role.MEMBER:
        messages.error(request, 'فقط اعضای کتابخانه می‌توانند امانت بگیرند.')
        return redirect('book_list')

    if request.method == 'POST':
        form = LoanRequestForm(request.POST)
        if form.is_valid():
            if _create_loan(request, form.cleaned_data['book']):
                return redirect('my_loans')
    else:
        form = LoanRequestForm()

    return render(request, 'library/loan_form.html', {
        'form': form,
        'mode': 'select',
    })


# افزودن کتاب جدید
@librarian_required
def add_book(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)

        if form.is_valid():
            book = form.save()
            messages.success(request, 'کتاب با موفقیت ثبت شد.')
            return redirect('book_detail', book_id=book.id)
    else:
        form = BookForm()

    return render(request, 'library/book_form.html', {'form': form})


# ویرایش کتاب
@librarian_required
def edit_book(request, book_id):
    book = get_object_or_404(Book, id=book_id)

    if request.method == 'POST':
        old_total = book.total_copies
        old_available = book.available_copies
        form = BookForm(request.POST, request.FILES, instance=book)

        if form.is_valid():
            borrowed_copies = max(old_total - old_available, 0)
            updated_book = form.save(commit=False)
            updated_book.available_copies = (
                updated_book.total_copies - borrowed_copies
            )

            if updated_book.available_copies < 0:
                form.add_error(
                    'total_copies',
                    'تعداد نسخه‌ها نمی‌تواند کمتر از نسخه‌های امانت‌داده‌شده باشد.'
                )
            else:
                updated_book.save()
                messages.success(request, 'اطلاعات کتاب با موفقیت ویرایش شد.')
                return redirect('book_detail', book_id=updated_book.id)
    else:
        form = BookForm(instance=book)

    return render(request, 'library/book_form.html', {
        'form': form,
        'book': book,
        'edit_mode': True,
    })


# حذف کتاب (نمایش صفحه تأیید در GET و حذف در POST)
@librarian_required
def delete_book(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    has_loans = book.loans.exists()

    if request.method == 'POST':
        if has_loans:
            messages.error(
                request,
                'این کتاب سابقه امانت دارد و امکان حذف آن وجود ندارد.'
            )
        else:
            book.delete()
            messages.success(request, 'کتاب با موفقیت حذف شد.')

        return redirect('book_list')

    return render(request, 'library/book_confirm_delete.html', {
        'book': book,
        'has_loans': has_loans,
    })


# نمایش درخواست‌های امانت برای کتابدار
@librarian_required
def loan_list(request):
    today = timezone.localdate()
    loans = list(
        Loan.objects.select_related('member', 'book')
        .order_by('-requested_at')
    )

    for loan in loans:
        loan.is_overdue = (
            loan.status == Loan.Status.ACTIVE
            and loan.due_date is not None
            and loan.due_date < today
        )
        loan.late_days = (
            (today - loan.due_date).days
            if loan.is_overdue
            else 0
        )
        loan.suggested_fine = loan.late_days * FINE_PER_DAY

    return render(request, 'library/loan_list.html', {
        'loans': loans,
        'today': today,
    })


# تأیید درخواست امانت
@librarian_required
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
    book.save(update_fields=['available_copies'])

    messages.success(request, 'درخواست تأیید شد.')
    return redirect('loan_list')


# رد درخواست امانت
@librarian_required
def reject_loan(request, loan_id):
    loan = get_object_or_404(Loan, id=loan_id)

    if loan.status != Loan.Status.PENDING:
        messages.error(request, 'این درخواست قبلاً بررسی شده است.')
        return redirect('loan_list')

    loan.status = Loan.Status.REJECTED
    loan.save()

    messages.success(request, 'درخواست رد شد.')
    return redirect('loan_list')


# ثبت بازگشت کتاب و محاسبه/ثبت جریمه
@librarian_required
def return_loan(request, loan_id):
    loan = get_object_or_404(
        Loan.objects.select_related('member', 'book'),
        id=loan_id
    )

    if loan.status != Loan.Status.ACTIVE:
        messages.error(request, 'این امانت فعال نیست.')
        return redirect('loan_list')

    today = timezone.localdate()
    late_days = 0

    if loan.due_date and today > loan.due_date:
        late_days = (today - loan.due_date).days

    suggested_fine = late_days * FINE_PER_DAY

    if request.method == 'POST':
        form = ReturnBookForm(request.POST)

        if form.is_valid():
            fine_amount = form.cleaned_data.get('fine_amount')

            if fine_amount is None:
                fine_amount = suggested_fine

            loan.return_date = today
            loan.status = Loan.Status.RETURNED
            loan.fine_amount = fine_amount
            loan.renewal_requested = False
            loan.save()

            book = loan.book
            if book.available_copies < book.total_copies:
                book.available_copies += 1
                book.save(update_fields=['available_copies'])

            messages.success(
                request,
                'بازگشت کتاب ثبت شد. جریمه: %s تومان' % f'{fine_amount:,}'
            )
            return redirect('loan_list')
    else:
        form = ReturnBookForm(initial={'fine_amount': suggested_fine})

    return render(request, 'library/return_book.html', {
        'loan': loan,
        'form': form,
        'late_days': late_days,
        'suggested_fine': suggested_fine,
        'fine_per_day': FINE_PER_DAY,
        'today': today,
    })


# نمایش امانت‌های عضو
@login_required
def my_loans(request):
    today = timezone.localdate()
    loans = list(
        Loan.objects.filter(member=request.user)
        .select_related('book')
        .order_by('-requested_at')
    )

    total_fine = 0

    for loan in loans:
        loan.is_overdue = (
            loan.status == Loan.Status.ACTIVE
            and loan.due_date is not None
            and loan.due_date < today
        )
        loan.late_days = (
            (today - loan.due_date).days
            if loan.is_overdue
            else 0
        )
        total_fine += loan.fine_amount

    return render(request, 'library/my_loans.html', {
        'loans': loans,
        'total_fine': total_fine,
        'today': today,
    })


# ثبت درخواست تمدید توسط عضو
@login_required
def request_renewal(request, loan_id):
    loan = get_object_or_404(
        Loan,
        id=loan_id,
        member=request.user
    )

    if loan.status != Loan.Status.ACTIVE:
        messages.error(request, 'فقط امانت‌های فعال قابل تمدید هستند.')
        return redirect('my_loans')

    if loan.due_date and loan.due_date < timezone.localdate():
        messages.error(
            request,
            'امانت شما دیرکرد دارد و ابتدا باید کتاب را بازگردانید.'
        )
        return redirect('my_loans')

    if loan.renewal_requested:
        messages.error(request, 'درخواست تمدید شما قبلاً ثبت شده است.')
        return redirect('my_loans')

    loan.renewal_requested = True
    loan.save(update_fields=['renewal_requested'])

    messages.success(
        request,
        'درخواست تمدید ثبت شد و منتظر تأیید کتابدار است.'
    )
    return redirect('my_loans')


# تأیید درخواست تمدید
@librarian_required
def approve_renewal(request, loan_id):
    loan = get_object_or_404(Loan, id=loan_id)

    if loan.status != Loan.Status.ACTIVE or not loan.renewal_requested:
        messages.error(request, 'درخواست تمدیدی برای این امانت وجود ندارد.')
        return redirect('loan_list')

    if loan.due_date is None:
        messages.error(request, 'تاریخ سررسید این امانت مشخص نیست.')
        return redirect('loan_list')

    loan.due_date += timedelta(days=LOAN_DAYS)
    loan.renewal_requested = False
    loan.save()

    messages.success(request, 'تمدید تأیید شد و تاریخ سررسید جابه‌جا شد.')
    return redirect('loan_list')


# رد درخواست تمدید
@librarian_required
def reject_renewal(request, loan_id):
    loan = get_object_or_404(Loan, id=loan_id)

    if loan.status != Loan.Status.ACTIVE or not loan.renewal_requested:
        messages.error(request, 'درخواست تمدیدی برای این امانت وجود ندارد.')
        return redirect('loan_list')

    loan.renewal_requested = False
    loan.save(update_fields=['renewal_requested'])

    messages.success(request, 'درخواست تمدید رد شد.')
    return redirect('loan_list')


# داشبورد کتابدار
@librarian_required
def dashboard(request):
    today = timezone.localdate()

    total_books = Book.objects.count()

    totals = Book.objects.aggregate(
        total=Sum('total_copies'),
        available=Sum('available_copies')
    )

    context = {
        'total_books': total_books,
        'total_copies': totals['total'] or 0,
        'available_copies': totals['available'] or 0,
        'pending_loans': Loan.objects.filter(
            status=Loan.Status.PENDING
        ).count(),
        'active_loans': Loan.objects.filter(
            status=Loan.Status.ACTIVE
        ).count(),
        'returned_loans': Loan.objects.filter(
            status=Loan.Status.RETURNED
        ).count(),
        'overdue_loans': Loan.objects.filter(
            status=Loan.Status.ACTIVE,
            due_date__lt=today,
        ).count(),
        'total_members': User.objects.filter(
            role=User.Role.MEMBER
        ).count(),
        'total_fines': Loan.objects.aggregate(
            total=Sum('fine_amount')
        )['total'] or 0,
    }

    return render(request, 'library/dashboard.html', context)
