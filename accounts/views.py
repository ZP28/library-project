from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from library.models import Book, Loan

from .forms import ProfileForm, RegisterForm
from .models import User


def is_librarian(user):
    return user.is_authenticated and user.role == User.Role.LIBRARIAN


librarian_required = user_passes_test(is_librarian, login_url='login')


def register(request):
    if request.user.is_authenticated:
        return redirect('book_list')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'حساب کاربری شما با موفقیت ایجاد شد. خوش آمدید!')
            return redirect('book_list')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


@librarian_required
def user_list(request):
    """فهرست اعضای کتابخانه برای کتابدار."""
    q = request.GET.get('q', '').strip()
    today = timezone.localdate()

    members = User.objects.filter(role=User.Role.MEMBER)

    if q:
        members = members.filter(
            Q(username__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(email__icontains=q)
        )

    members = members.annotate(
        total_loans=Count('loans'),
        active_loans=Count(
            'loans',
            filter=Q(loans__status=Loan.Status.ACTIVE),
        ),
        pending_loans=Count(
            'loans',
            filter=Q(loans__status=Loan.Status.PENDING),
        ),
        overdue_loans=Count(
            'loans',
            filter=Q(
                loans__status=Loan.Status.ACTIVE,
                loans__due_date__lt=today,
            ),
        ),
    ).order_by('username')

    return render(request, 'accounts/user_list.html', {
        'members': members,
        'q': q,
        'total_members': members.count(),
    })


@librarian_required
def user_detail(request, user_id):
    """نمایش اطلاعات و سابقه امانت یک عضو."""
    member = get_object_or_404(
        User,
        id=user_id,
        role=User.Role.MEMBER,
    )

    today = timezone.localdate()
    loans = list(
        member.loans.select_related('book').order_by('-requested_at')
    )

    active_loans = 0
    pending_loans = 0
    overdue_loans = 0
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

        if loan.status == Loan.Status.ACTIVE:
            active_loans += 1
        elif loan.status == Loan.Status.PENDING:
            pending_loans += 1

        if loan.is_overdue:
            overdue_loans += 1

        total_fine += loan.fine_amount

    return render(request, 'accounts/user_detail.html', {
        'member': member,
        'loans': loans,
        'active_loans': active_loans,
        'pending_loans': pending_loans,
        'overdue_loans': overdue_loans,
        'total_fine': total_fine,
    })


@login_required
def user_dashboard(request):
    """داشبورد شخصی عضو کتابخانه."""
    if is_librarian(request.user):
        return redirect('dashboard')

    today = timezone.localdate()
    loans = list(
        request.user.loans.select_related('book').order_by('-requested_at')
    )

    active_loans = 0
    pending_loans = 0
    overdue_loans = 0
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

        if loan.status == Loan.Status.ACTIVE:
            active_loans += 1
        elif loan.status == Loan.Status.PENDING:
            pending_loans += 1

        if loan.is_overdue:
            overdue_loans += 1

        total_fine += loan.fine_amount

    return render(request, 'accounts/user_dashboard.html', {
        'loans': loans,
        'recent_loans': loans[:5],
        'active_loans': active_loans,
        'pending_loans': pending_loans,
        'overdue_loans': overdue_loans,
        'total_fine': total_fine,
        'available_books': Book.objects.filter(available_copies__gt=0).count(),
    })


@login_required
def profile(request):
    """مشاهده و ویرایش اطلاعات حساب کاربری."""
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'اطلاعات حساب کاربری با موفقیت به‌روزرسانی شد.')
            return redirect('profile')
    else:
        form = ProfileForm(instance=request.user)

    loans = request.user.loans.all()
    total_fine = loans.aggregate(total=Sum('fine_amount'))['total'] or 0

    return render(request, 'accounts/profile.html', {
        'form': form,
        'total_loans': loans.count(),
        'active_loans_count': loans.filter(status=Loan.Status.ACTIVE).count(),
        'total_fine': total_fine,
    })
