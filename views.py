from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from .models import Account, Transaction
from .forms import RegisterForm
from django.db import transaction as db_transaction
from django.contrib import messages

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.models import User
from .models import Account, Transaction
from decimal import Decimal

#Create your view here
def register(request):
    form = RegisterForm(request.POST or None)

    if request.method == "POST":
        if form.is_valid():
            user = form.save()
            user.set_password(user.password)
            user.save()

            Account.objects.create(user=user)
            return redirect('login')

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.method == "POST":
        username = request.POST['username']
        password = request.POST['password']

        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('dashboard')

    return render(request, 'accounts/login.html')

@login_required
def logout_view(request):
    logout(request)
    messages.success(request, "Logged out successfully!")
    return redirect('login')

@login_required
def dashboard(request):
    account = Account.objects.get(user=request.user)
    return render(request, 'accounts/dashboard.html', {'account': account})


@login_required
def deposit(request):
    account = Account.objects.get(user=request.user)

    if request.method == "POST":
        amount = Decimal(request.POST['amount'])
        account.balance += amount
        account.save()

        Transaction.objects.create(
            account=account,
            transaction_type='DEPOSIT',
            amount=amount
        )
        return redirect('dashboard')

    return render(request, 'accounts/deposit.html')


@login_required
def withdraw(request):
    account = Account.objects.get(user=request.user)

    if request.method == "POST":
        amount = Decimal(request.POST['amount'])

        if amount <= 0:
            messages.error(request, "Invalid Amount")
        elif amount > account.balance:
            messages.error(request, "Insufficient Balance")
        else:
            account.balance -= amount
            account.save()
            messages.success(request, "Amount Withdrawn Successfully")
            return redirect('dashboard')

    return render(request, 'accounts/withdraw.html')

@login_required
@db_transaction.atomic
def transfer(request):
    sender = Account.objects.get(user=request.user)

    if request.method == "POST":
        receiver_acc_no = request.POST['account_number']
        amount = float(request.POST['amount'])

        receiver = Account.objects.get(account_number=receiver_acc_no)

        if sender.balance >= amount:
            sender.balance -= amount
            receiver.balance += amount
            sender.save()
            receiver.save()

            Transaction.objects.create(
                account=sender,
                transaction_type='TRANSFER',
                amount=amount,
                description=f"Transferred to {receiver.user.username}"
            )
        return redirect('dashboard')

    return render(request, 'accounts/transfer.html')


@login_required
def transactions(request):
    account = Account.objects.get(user=request.user)
    transactions = Transaction.objects.filter(account=account)
    return render(request, 'accounts/transactions.html', {'transactions': transactions})



@staff_member_required
def admin_dashboard(request):
    total_users = User.objects.count()
    total_accounts = Account.objects.count()
    total_transactions = Transaction.objects.count()

    total_balance = sum([acc.balance for acc in Account.objects.all()])

    context = {
        'total_users': total_users,
        'total_accounts': total_accounts,
        'total_transactions': total_transactions,
        'total_balance': total_balance
    }

    return render(request, 'accounts/admin_dashboard.html', context)
