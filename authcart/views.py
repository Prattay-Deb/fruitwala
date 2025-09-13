from django.shortcuts import render,redirect,HttpResponse
from django.contrib.auth.models import User
from django.views.generic import View
from django.contrib import messages
from django.template.loader import render_to_string
from django.utils.http import urlsafe_base64_decode,urlsafe_base64_encode
from .utils import TokenGenerator,generate_token
from django.utils.encoding import force_bytes, force_str, DjangoUnicodeDecodeError
from django.core.mail import EmailMessage
from django.conf import settings

from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.contrib.auth import authenticate,login,logout
# Create your views here.
def signup(request):
    if request.method=="POST":
        email = request.POST['email']
        username = request.POST['username']
        password = request.POST['pass1']
        confirm_password = request.POST['pass2']
        
        if password != confirm_password:
            messages.warning(request, "Password is Not Matching")
            return render(request, 'signup.html')
                   
        try:
            if User.objects.filter(email=email).exists():
                messages.info(request, "Email is already taken")
                return render(request, 'signup.html')
            if User.objects.filter(username=username).exists():
                messages.info(request, "Username is already taken")
                return render(request, 'signup.html')
        except Exception as identifier:
            pass
        
        # Create user with username and email separately
        user = User.objects.create_user(username=username, email=email, password=password)
        user.is_active = True
        user.save()
        messages.success(request,"Account created successfully. Please login.")
        return redirect('/auth/login/')
    return render(request,"signup.html")



def handlelogin(request):
    if request.method=="POST":
        username_or_email = request.POST['email']
        userpassword = request.POST['pass1']
        
        # Try to authenticate with username/password
        myuser = authenticate(username=username_or_email, password=userpassword)
        
        # If that fails, try to find user by email
        if myuser is None:
            try:
                user = User.objects.get(email=username_or_email)
                myuser = authenticate(username=user.username, password=userpassword)
            except User.DoesNotExist:
                pass

        if myuser is not None:
            login(request,myuser)
            messages.success(request,"Login Success")
            return redirect('/')

        else:
            messages.error(request,"Invalid Credentials")
            return redirect('/auth/login')

    return render(request,'login.html')  






def handlelogout(request):
    logout(request)
    messages.info(request,"Logout Success")
    return redirect('/auth/login')


class RequestResetEmailView(View):
    def get(self,request):
        return render(request,'request-reset-email.html')

    def post(self,request):
        email = request.POST['email']
        user = User.objects.filter(email=email)

        if user.exists():
            # Instead of sending email, show password reset form directly
            request.session['reset_user_id'] = user[0].pk
            return redirect('/auth/set-new-password/')
        else:
            messages.warning(request, "No user found with that email.")
            return render(request, 'request-reset-email.html')

class SetNewPasswordView(View):
    def get(self, request):
        user_id = request.session.get('reset_user_id')
        if not user_id:
            messages.warning(request, "Session expired or invalid request.")
            return redirect('/auth/request-reset-email/')
        return render(request, 'set-new-password.html')

    def post(self, request):
        user_id = request.session.get('reset_user_id')
        if not user_id:
            messages.warning(request, "Session expired or invalid request.")
            return redirect('/auth/request-reset-email/')

        password = request.POST['pass1']
        confirm_password = request.POST['pass2']
        if password != confirm_password:
            messages.warning(request, "Password is Not Matching")
            return render(request, 'set-new-password.html')

        try:
            user = User.objects.get(pk=user_id)
            user.set_password(password)
            user.save()
            # Remove user_id from session after reset
            del request.session['reset_user_id']
            messages.success(request, "Password Reset Success. Please login with your new password.")
            return redirect('/auth/login/')
        except Exception:
            messages.error(request, "Something Went Wrong")
            return render(request, 'set-new-password.html')
