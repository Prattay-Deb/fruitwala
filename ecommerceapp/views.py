from django.shortcuts import render,redirect
from ecommerceapp.models import Contact,Product,OrderUpdate,Orders
from django.contrib import messages
from math import ceil
from ecommerceapp import keys
from django.conf import settings
import json

# Create your views here.
def index(request):

    allProds = []
    catprods = Product.objects.values('category','id')
    cats = {item['category'] for item in catprods}
    # Desired order
    ordered_cats = ["Seasonal Favorites", "Exotic Picks", "Tropical Fruits"]
    # Add desired categories first if present
    for cat in ordered_cats:
        if cat in cats:
            prod = Product.objects.filter(category=cat)
            n = len(prod)
            nSlides = n // 4 + ceil((n / 4) - (n // 4))
            allProds.append([prod, range(1, nSlides), nSlides])
    # Add any other categories (not in ordered_cats) at the end
    for cat in cats:
        if cat not in ordered_cats:
            prod = Product.objects.filter(category=cat)
            n = len(prod)
            nSlides = n // 4 + ceil((n / 4) - (n // 4))
            allProds.append([prod, range(1, nSlides), nSlides])

    params = {'allProds': allProds}
    return render(request, "index.html", params)

    
def contact(request):
    if request.method=="POST":
        name=request.POST.get("name")
        email=request.POST.get("email")
        desc=request.POST.get("desc")
        pnumber=request.POST.get("pnumber")
        myquery=Contact(name=name,email=email,desc=desc,phonenumber=pnumber)
        myquery.save()
        messages.info(request,"we will get back to you soon..")
        return render(request,"contact.html")


    return render(request,"contact.html")

def about(request):
    return render(request,"about.html")



def checkout(request):
    from django.contrib import messages
    if not request.user.is_authenticated:
        messages.warning(request,"Login & Try Again")
        return redirect('/auth/login')

    if request.method=="POST":
        items_json = request.POST.get('itemsJson', '')
        name = request.POST.get('name', '')
        amount = request.POST.get('amt')
        email = request.POST.get('email', '')
        address1 = request.POST.get('address1', '')
        address2 = request.POST.get('address2','')
        city = request.POST.get('city', '')
        state = request.POST.get('state', '')
        zip_code = request.POST.get('zip_code', '')
        phone = request.POST.get('phone', '')
        # Prevent order placement if cart is empty
        import json
        try:
            cart_data = json.loads(items_json)
        except Exception:
            cart_data = {}
        if not cart_data or all(qty == 0 for qty, *_ in cart_data.values()):
            from django.contrib import messages
            messages.error(request, "Your cart is empty! Please add items before placing an order.")
            return render(request, 'checkout.html')
        Order = Orders(items_json=items_json,name=name,amount=amount, email=email, address1=address1,address2=address2,city=city,state=state,zip_code=zip_code,phone=phone)
        print(amount)
        Order.save()
        update = OrderUpdate(order_id=Order.order_id,update_desc="the order has been placed")
        update.save()
        # Automatically mark payment as PAID for test app
        Order.paymentstatus = "PAID"
        Order.save()
        response_dict = {
            'ORDERID': Order.order_id,
            'TXNAMOUNT': amount,
            'RESPCODE': '01',
            'RESPMSG': 'Payment successful (test mode)',
            'paymentstatus': 'PAID'
        }
        return render(request, 'paymentstatus.html', {'response': response_dict})

    return render(request, 'checkout.html')





def profile(request):
    if not request.user.is_authenticated:
        messages.warning(request,"Login & Try Again")
        return redirect('/auth/login')
    
    currentuser = request.user
    
    # Handle profile update form submission
    if request.method == "POST":
        from authcart.models import UserProfile
        
        # Get or create user profile
        profile, created = UserProfile.objects.get_or_create(user=currentuser)
        
        # Update user fields
        currentuser.first_name = request.POST.get('first_name', '')
        currentuser.last_name = request.POST.get('last_name', '')
        currentuser.email = request.POST.get('email', '')
        currentuser.save()
        
        # Update profile fields
        profile.phone = request.POST.get('phone', '')
        profile.date_of_birth = request.POST.get('date_of_birth') or None
        profile.address = request.POST.get('address', '')
        profile.bio = request.POST.get('bio', '')
        
        # Handle profile picture upload
        if 'profile_picture' in request.FILES:
            profile.profile_picture = request.FILES['profile_picture']
        
        profile.save()
        messages.success(request, "Profile updated successfully!")
        return redirect('/profile')
    
    # Get order history
    import json
    items = Orders.objects.filter(email=currentuser.email)
    rid = ""
    status = []
    items_with_products = []
    for i in items:
        myid = i.oid
        if myid:
            rid = myid.replace("ShopyCart","")
        # Parse items_json for display
        try:
            products_raw = json.loads(i.items_json)
        except Exception:
            products_raw = {}
        # Format products for display
        products = []
        for key, value in products_raw.items():
            # value can be [qty, name, price] or dict
            if isinstance(value, list) and len(value) == 3:
                # Get product unit from database
                try:
                    product = Product.objects.get(product_name=value[1])
                    unit = product.unit
                except Product.DoesNotExist:
                    unit = 'kg'  # default unit
                # Clean the price value to remove any existing unit text
                price = value[2]
                if isinstance(price, str):
                    price = price.replace('Tk/kg', '').replace('Tk/piece', '').replace('Tk/dozen', '').replace('Tk/gm', '').strip()
                products.append({
                    'code': key,
                    'quantity': value[0],
                    'name': value[1],
                    'price': price,
                    'unit': unit
                })
            elif isinstance(value, dict):
                products.append({
                    'code': key,
                    'quantity': value.get('quantity', ''),
                    'name': value.get('name', key),
                    'price': value.get('price', '')
                })
            else:
                products.append({
                    'code': key,
                    'quantity': value,
                    'name': key,
                    'price': ''
                })
        items_with_products.append({
            'order': i,
            'products': products
        })
    try:
        if rid and rid.isdigit():
            status = OrderUpdate.objects.filter(order_id=int(rid))
        else:
            status = []
    except ValueError:
        status = []
    context = {"items_with_products": items_with_products, "status": status}
    return render(request, "profile.html", context)